"""XML/XPath regression tests. These do not run RimWorld.

Optional integration inputs are read-only local checkouts of the original defs;
no original mod or game files are included in this project.
"""
import argparse
import copy
from pathlib import Path
import unittest
from lxml import etree as E

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "Mod" if (ROOT / "Mod").is_dir() else ROOT
TARGETS = frozenset(("VEE_DryRiverBank", "VEE_DryRiverBed", "VEE_Salt",
                     "VEE_SaltySand", "VEE_GravelBeach", "VEE_PebbleDunes"))
NEGATIVES = ("VEE_IrradiatedSoil", "VEE_Quicksand", "VEE_AnimaCrackedSoil",
             "VEE_AnimaSoftSand", "VEE_RedSoftSand", "VEE_SoftVolcanicSand")
PARSER = E.XMLParser(remove_blank_text=True, resolve_entities=False, no_network=True)
OPTIONS = None


def parse(path):
    return E.parse(str(path), PARSER).getroot()


def canonical(node):
    return E.tostring(node, method="c14n", with_comments=False)


def apply_patch(document):
    """Model only the two used native operations, using XPath 1.0.

    Native 1.7.4981 IL was separately checked: Conditional skips a missing
    nomatch branch successfully; Add appends imported value nodes to matches.
    This is an offline model, not execution of the game's patch engine.
    """
    operation = parse(MOD / "Patches/Bridgeable.xml").find("Operation")
    assert operation.get("Class") == "PatchOperationConditional"
    if not document.xpath(operation.findtext("xpath")):
        assert operation.find("nomatch") is None
        return 0
    match = operation.find("match")
    assert match.get("Class") == "PatchOperationAdd"
    selected = document.xpath(match.findtext("xpath"))
    assert selected
    for parent in selected:
        for child in match.find("value"):
            parent.append(copy.deepcopy(child))
    return len(selected)


def fixture(names=None):
    root = E.Element("Defs")
    for name in sorted(names if names is not None else TARGETS | set(NEGATIVES)):
        terrain = E.SubElement(root, "TerrainDef", ParentName="Sand")
        E.SubElement(terrain, "defName").text = name
        affords = E.SubElement(terrain, "affordances", Inherit="false")
        for item in ("Light", "Walkable", "Diggable"):
            E.SubElement(affords, "li").text = item
        E.SubElement(terrain, "pathCost").text = "4"
    return root


def get(root, name):
    return root.xpath("/Defs/TerrainDef[defName=$name]", name=name)[0]


def strip_our_addition(root):
    for terrain in root:
        if terrain.findtext("defName") in TARGETS:
            for item in terrain.xpath("affordances/li[text()='Bridgeable']"):
                item.getparent().remove(item)


class PatchTests(unittest.TestCase):
    def test_01_xml_parses(self):
        self.assertEqual(parse(MOD / "Patches/Bridgeable.xml").tag, "Patch")
        self.assertEqual(parse(MOD / "About/About.xml").tag, "ModMetaData")

    def test_02_only_native_operations_and_bridgeable_payload(self):
        patch = parse(MOD / "Patches/Bridgeable.xml")
        self.assertEqual(patch.xpath("//@Class"),
                         ["PatchOperationConditional", "PatchOperationAdd"])
        self.assertEqual(patch.xpath("//value/*/text()"), ["Bridgeable"])
        self.assertEqual(patch.xpath("//Operation/xpath/text()"),
                         patch.xpath("//match/xpath/text()"))

    def test_03_exactly_six_targets(self):
        root = fixture()
        self.assertEqual(apply_patch(root), 6)
        self.assertEqual({t.findtext("defName") for t in root
                          if "Bridgeable" in t.xpath("affordances/li/text()")}, TARGETS)

    def test_04_idempotent(self):
        root = fixture()
        apply_patch(root)
        before = canonical(root)
        self.assertEqual(apply_patch(root), 0)
        self.assertEqual(canonical(root), before)

    def test_05_existing_marker_not_duplicated(self):
        root = fixture()
        for name in TARGETS:
            E.SubElement(get(root, name).find("affordances"), "li").text = "Bridgeable"
        before = canonical(root)
        self.assertEqual(apply_patch(root), 0)
        self.assertEqual(canonical(root), before)

    def test_06_existing_foreign_duplicates_not_modified(self):
        root = fixture()
        for _ in range(2):
            E.SubElement(get(root, "VEE_Salt").find("affordances"), "li").text = "Bridgeable"
        self.assertEqual(apply_patch(root), 5)
        self.assertEqual(get(root, "VEE_Salt").xpath("count(affordances/li[.='Bridgeable'])"), 2)

    def test_07_all_missing_is_noop(self):
        root = fixture(NEGATIVES)
        before = canonical(root)
        self.assertEqual(apply_patch(root), 0)
        self.assertEqual(canonical(root), before)

    def test_08_each_missing_definition_is_safe(self):
        for name in TARGETS:
            with self.subTest(name=name):
                root = fixture(TARGETS - {name})
                self.assertEqual(apply_patch(root), 5)

    def test_09_missing_affordance_list_is_skipped(self):
        root = fixture()
        terrain = get(root, "VEE_Salt")
        terrain.remove(terrain.find("affordances"))
        before = canonical(terrain)
        self.assertEqual(apply_patch(root), 5)
        self.assertEqual(canonical(terrain), before)

    def test_10_empty_existing_list_supported(self):
        root = fixture(("VEE_Salt",))
        get(root, "VEE_Salt").find("affordances").clear()
        self.assertEqual(apply_patch(root), 1)

    def test_11_similar_names_are_not_targets(self):
        root = fixture([name + "Extra" for name in TARGETS])
        self.assertEqual(apply_patch(root), 0)

    def test_12_other_def_classes_are_not_targets(self):
        root = fixture(TARGETS)
        for node in root:
            node.tag = "ThingDef"
        self.assertEqual(apply_patch(root), 0)

    def test_13_no_changes_except_the_added_tag(self):
        root = fixture()
        before = canonical(root)
        apply_patch(root)
        strip_our_addition(root)
        self.assertEqual(canonical(root), before)

    def test_14_missing_heavy_and_drysto_not_invented(self):
        root = fixture()
        apply_patch(root)
        self.assertFalse(root.xpath("//li[text()='Heavy'] | //driesTo"))

    def test_15_metadata_dependencies_and_load_order(self):
        about = parse(MOD / "About/About.xml")
        expected = {"Ludeon.RimWorld.Odyssey", "VanillaExpanded.VExplorationE"}
        self.assertEqual(set(about.xpath("modDependencies/li/packageId/text()")), expected)
        self.assertEqual(set(about.xpath("loadAfter/li/text()")), expected)
        self.assertEqual(about.xpath("supportedVersions/li/text()"), ["1.7"])
        self.assertEqual(about.findtext("packageId"), "shadowfish.vle.bridgecompatibility")

    def test_16_no_new_defs_assemblies_or_commands(self):
        self.assertFalse((MOD / "Defs").exists())
        self.assertFalse((MOD / "Assemblies").exists())
        self.assertEqual(len(list((MOD / "Patches").glob("*.xml"))), 1)
        self.assertFalse(parse(MOD / "Patches/Bridgeable.xml").xpath("//Designator | //ThingDef | //TerrainDef"))

    def test_17_preserve_unrelated_markers_and_inheritance(self):
        root = fixture()
        E.SubElement(get(root, "VEE_Salt").find("affordances"), "li").text = "OtherModSupport"
        apply_patch(root)
        salt = get(root, "VEE_Salt")
        self.assertEqual(salt.find("affordances").get("Inherit"), "false")
        self.assertIn("OtherModSupport", salt.xpath("affordances/li/text()"))


class AuthorIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not OPTIONS.vle_source or not OPTIONS.core_natural:
            raise unittest.SkipTest("Provide --vle-source and --core-natural for original-def integration")
        source = Path(OPTIONS.vle_source)
        cls.root = E.Element("Defs")
        for file in sorted((source / "1.6/Defs/TerrainDefs").glob("*.xml")):
            for node in parse(file):
                cls.root.append(copy.deepcopy(node))
        cls.core = parse(OPTIONS.core_natural)
        cls.named = {n.get("Name"): n for n in list(cls.core) + list(cls.root) if n.get("Name")}
        cls.load = parse(source / "loadFolders.xml")

    def test_18_author_17_loads_16(self):
        self.assertEqual(self.load.xpath("v1.7/li/text()"), ["/", "1.6"])

    def test_19_author_source_has_expected_48_defs(self):
        self.assertEqual(len(self.root.xpath("TerrainDef[defName]")), 48)
        for name in TARGETS:
            self.assertEqual(len(self.root.xpath("TerrainDef[defName=$n]", n=name)), 1)

    def test_20_real_xml_only_six_tag_additions(self):
        root = copy.deepcopy(self.root)
        before = canonical(root)
        self.assertEqual(apply_patch(root), 6)
        strip_our_addition(root)
        self.assertEqual(canonical(root), before)

    def test_21_real_idempotence(self):
        root = copy.deepcopy(self.root)
        apply_patch(root)
        before = canonical(root)
        self.assertEqual(apply_patch(root), 0)
        self.assertEqual(canonical(root), before)

    def test_22_original_inheritance_and_effective_affordances(self):
        def resolve(node, field):
            value = node.find(field)
            parent = self.named.get(node.get("ParentName"))
            inherited = resolve(parent, field) if parent is not None else []
            if value is None:
                return inherited
            if field == "affordances":
                own = value.xpath("li/text()")
                return own if value.get("Inherit", "true").lower() == "false" else inherited + own
            return [value.text] if value.text else []
        root = copy.deepcopy(self.root)
        for name in TARGETS:
            terrain = get(root, name)
            before = set(resolve(terrain, "affordances"))
            self.assertIn("Light", before)
            self.assertIn("Walkable", before)
            self.assertTrue(before.isdisjoint({"Medium", "Heavy", "Bridgeable"}))
            self.assertEqual(resolve(terrain, "driesTo"), [])
        apply_patch(root)
        for name in TARGETS:
            terrain = get(root, name)
            self.assertIn("Bridgeable", resolve(terrain, "affordances"))
            self.assertNotIn("Heavy", resolve(terrain, "affordances"))

    def test_23_all_non_targets_and_special_terrain_unchanged(self):
        root = copy.deepcopy(self.root)
        before = {n.findtext("defName"): canonical(n) for n in root
                  if n.findtext("defName") and n.findtext("defName") not in TARGETS}
        apply_patch(root)
        for name, contents in before.items():
            self.assertEqual(canonical(get(root, name)), contents)
        for name in NEGATIVES:
            self.assertIn(name, before)

    def test_24_author_partial_and_already_patched_are_safe(self):
        for missing in TARGETS:
            root = copy.deepcopy(self.root)
            root.remove(get(root, missing))
            self.assertEqual(apply_patch(root), 5)
            self.assertEqual(apply_patch(root), 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--vle-source")
    parser.add_argument("--core-natural")
    OPTIONS, rest = parser.parse_known_args()
    unittest.main(argv=[__file__] + rest, verbosity=2)
