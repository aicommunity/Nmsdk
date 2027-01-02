"""Check private review preparation. All synthetic answers stay in memory."""
from copy import deepcopy
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile
from unittest.mock import patch

import independent_review as review
from test_transfer_check import fixture


class TestIndependentReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.material = review.materials()
        cls.files, cls.data, cls.revision = cls.material

    def setUp(self):
        cache = patch.object(review, "materials", return_value=self.material)
        cache.start()
        self.addCleanup(cache.stop)
        private = TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.folder = Path(private.name) / "review"
        review.prepare(self.folder)

    def test_issued_kit_native_replays(self):
        evidence = review.load(review.DOC / "ParticipantKits.json")
        self.assertEqual(evidence["revision"], self.revision)
        self.assertEqual(evidence["assets"], review.assets.REVIEW)
        for sheet in review.SHEETS:
            kit = evidence["kits"][sheet]
            trial = kit["nativeTrial"]
            self.assertIs(trial["human"], False)
            rows = trial["runs"]
            self.assertEqual(set(rows), {"fixed", sheet + "a", sheet + "b", "replay"})
            self.assertEqual(len({r["id"] for r in rows.values()}), 4)
            self.assertEqual(len({r["receiptSha256"] for r in rows.values()}), 4)
            for key, stamp in kit["traces"].items():
                self.assertEqual((rows[key]["actor"], rows[key]["trace"]), ("browser", stamp))
            primary, replay = rows[sheet + "b"], rows["replay"]
            self.assertEqual(replay["actor"], "window")
            self.assertEqual(replay["replayOf"], primary["id"])
            self.assertEqual(replay["originalReceipt"], primary["receiptSha256"])
            for key in ("trace", "heights", "CSNM", "IaF"):
                self.assertEqual(replay[key], primary[key])
            self.assertIs(replay["matchesArchive"], False)
            self.assertNotEqual(replay["trace"], rows["fixed"]["trace"])

    def test_participant_zip_matches_sheet_and_edition_without_launch(self):
        archive = self.folder.parent / "kit.zip"
        with zipfile.ZipFile(archive, "x") as z:
            z.writestr("Task.md", (self.folder / "handouts/F/Participant-F.ru.md").read_bytes())
            z.writestr("Service/NeuroModelerPortal.exe", b"fixture")
        raw = archive.read_bytes()
        pin = review.assets.sha(raw)
        row = dict(bytes=len(raw), sha256=pin, files=2)
        before = review.inspect(self.folder)
        evidence = dict(revision=before["revision"], assets=review.assets.REVIEW,
                        portal=review.assets.sha(b"fixture"), kits={"F": row, "G": row})
        load = review.load
        with patch.object(review, "load", side_effect=lambda p: evidence if p.name == "ParticipantKits.json" else load(p)), \
                patch.object(review.assets, "verify_executable") as launch:
            result = review.inspect_kit(self.folder, "F", archive)
            self.assertEqual(result.pop("kit")["sha256"], pin)
            self.assertEqual(result, before)
            with self.assertRaises(ValueError):
                review.inspect_kit(self.folder, "G", archive)
            archive.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            with self.assertRaises(ValueError):
                review.inspect_kit(self.folder, "F", archive)
            evidence["revision"] = "0" * 64
            with self.assertRaises(review.DifferentEdition):
                review.inspect_kit(self.folder, "F", archive)
            launch.assert_not_called()

    def test_scope_and_sources(self):
        self.assertEqual({k: len(v) for k, v in self.data.items()},
                         {"science": 64, "methods": 116, "course": 10})
        science, methods = self.data["science"], self.data["methods"]
        self.assertEqual(science["source-28"]["edition"]["pages"]["8"]["print"], 306)
        self.assertEqual(science["Fig5"]["exercise"], "28.01")
        self.assertEqual(science["Iris2022"]["exercise"], "30.01")
        self.assertEqual(set(science["30.05"]["recognition"]["projects"]),
                         {"Stage05", "Stage06", "Lag05", "Lag06"})
        self.assertEqual(len(science["30.05"]["archive"]["authorRecords"]), 14)
        self.assertEqual(methods["30.05"]["comparison"]["input"], 5)
        self.assertNotIn("recognition", methods["30.05"])
        self.assertNotIn("recognitionLinux", methods["30.05"])
        windows = science["30.05"]["recognition"]
        linux = science["30.05"]["recognitionLinux"]
        self.assertEqual((windows["os"], linux["os"]), ("windows", "linux"))
        self.assertEqual(windows["version"], linux["version"])
        self.assertNotEqual(windows["console"], linux["console"])
        self.assertEqual(windows["projects"].keys(), linux["projects"].keys())
        grid = methods["30.05"]["comparison"]["grid"]
        self.assertEqual((grid["05"], grid["06"], grid["measured"]), ([601, 601], [601, 602], False))
        self.assertEqual(len(review.DEVELOPER), 10)
        for key in ("devInstalledSteps", "devSignalNote", "devPairNote", "devValidation"):
            self.assertEqual(methods["10-" + key]["element"], key)
            self.assertTrue(methods["10-" + key]["review"])
        self.assertIn("Amplitude", methods["10-devPairNote"]["review"])
        self.assertEqual(sum("testInput" in e for e in methods.values()), 18)
        self.assertEqual(sum(len(e["exercise"]["fields"]) for e in methods.values() if "testInput" in e), 53)
        self.assertEqual(sum("action" in e and e["action"] is None for e in methods.values()), 6)
        for key in ("05.04", "08.04", "15.02", "28.01", "30.01"):
            self.assertIn("exercise", methods[key])
            self.assertNotIn("exercise", science[key])

    def test_separation_and_no_credit(self):
        summary = review.inspect(self.folder)
        self.assertEqual(summary["buildCount"], 0)
        self.assertEqual(summary["reports"]["science"], {"pending": 64})
        self.assertEqual(summary["reports"]["methods"], {"pending": 116})
        for sheet in review.SHEETS:
            files = list((self.folder / "handouts" / sheet).iterdir())
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].read_bytes(), review.assets.lf(
                (review.TRANSFER / f"Participant-{sheet}.ru.md").read_bytes()))
            self.assertEqual(summary["reports"]["course-" + sheet], {"pending": 10})
            self.assertEqual(summary["reports"]["transfer-" + sheet]["observations"], 0)
        self.assertNotIn("accepted", json.dumps(summary))

    def test_stale_review_stops_before_portal_start(self):
        path = self.folder / "Manifest.json"
        previous = review.load(path)
        previous["assets"] = "0" * 64
        path.write_bytes(review.encode(previous))
        with patch.object(review.assets, "verify_executable") as start:
            with self.assertRaises(review.DifferentEdition):
                review.inspect_portal(self.folder, Path("portal"))
            start.assert_not_called()

    def test_running_portal_does_not_grant_credit_or_change_pack(self):
        before = review.inspect(self.folder)
        pin = "f" * 64
        result = dict(exeSha256=pin, served={"default": {"/": {}}, "workspace": {"/": {}}})
        with patch.object(review.assets, "verify_executable", return_value=result) as start:
            report = review.inspect_portal(self.folder, Path("portal"))
            self.assertEqual(start.call_args.args[0], Path("portal"))
        self.assertEqual(report.pop("portal"), dict(assets=review.assets.REVIEW, exeSha256=pin,
                                                    requests={"default": 1, "workspace": 1}))
        self.assertEqual(report, before)
        self.assertEqual(review.inspect(self.folder), before)

    def test_different_lesson_names_only_the_public_route(self):
        path = "/course-developer.js"
        with self.assertRaises(review.assets.ResourceMismatch) as error:
            review.assets.response(path, b"reviewed", b"", 200, review.assets.MIME[".js"], b"old-content")
        self.assertEqual(error.exception.route, path)
        self.assertNotIn("old-content", str(error.exception))

    def test_reject_other_executable_and_mid_check_change(self):
        exe = self.folder.parent / "portal"
        exe.write_bytes(b"first")
        folder = exe.parent / "data"
        folder.mkdir()
        _, data, _ = review.assets.sources(review.ROOT)
        with patch.object(review.assets, "exercise") as check:
            with self.assertRaises(review.PortalMismatch):
                review.inspect_portal(self.folder, exe)
            check.assert_not_called()
            for name, raw in data.items():
                (folder / name).write_bytes(raw)
            check.side_effect = lambda *args: exe.write_bytes(b"second")
            with self.assertRaisesRegex(ValueError, "изменилась"):
                review.assets.verify_executable(exe, {}, data, b"")
            self.assertEqual([call.args[-1] for call in check.call_args_list], [False, True])

    def test_public_portal_requires_matching_identity_and_all_reviewed_assets(self):
        archive = self.folder.parent / "source.zip"
        exe = self.folder.parent / "portal"
        with zipfile.ZipFile(archive, "x") as source:
            for name in ("Scripts/Distribution/public_inputs.json", "Bin/ClDesc/PulseLibrary/Naming.json",
                         "App/ResearchPortal/web/components.js", "Bin/Help/ru/components/ComponentGuide.json",
                         "Bin/Help/ru/components/properties.json"):
                source.writestr(name, review.assets.lf((review.ROOT / name).read_bytes()))
        pin = review.assets.sha(archive.read_bytes())
        files = review.assets.sources(review.ROOT)[0]
        for kind in ("standard", "developer", "modular"):
            exe.write_bytes(f"NMSDK.DISTRIBUTION.v1|NeuroModelerPortal|{kind}|0.0.0.24|{pin}|\0".encode())
            if kind == "modular":
                with self.assertRaises(ValueError):
                    review.public_resources(exe, archive, files)
                continue
            public, info = review.public_resources(exe, archive, files)
            self.assertEqual(info["snapshot"], pin)
            self.assertEqual(info["profile"], kind)
            self.assertEqual(info["version"], "0.0.0.24")
            self.assertEqual({k for k in files if files[k] != public[k]},
                             {"/components.js", "/components/properties.json", "/components/ComponentGuide.json"})
            with self.assertRaises(ValueError):
                review.public_resources(exe, archive, {**files, "/network.js": b"old version"})
            with self.assertRaises(ValueError):
                review.public_resources(exe, archive, {k: v for k, v in files.items() if k != "/guide.json"})
            exe.write_bytes(exe.read_bytes().replace(pin.encode(), b"0" * 64))
            with patch.object(review.assets, "verify_executable") as start:
                with self.assertRaises(review.PortalMismatch):
                    review.inspect_portal(self.folder, exe, archive)
                start.assert_not_called()

    def test_protect_existing_folder_and_sources(self):
        with self.assertRaises(FileExistsError):
            review.prepare(self.folder)
        with self.assertRaises(ValueError):
            review.prepare(review.ROOT / "Docs" / "PrivateReview")

    def test_changed_materials(self):
        (self.folder / "science/Materials.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "different material"):
            review.inspect(self.folder)

    def test_observer_pack_and_rehearsal(self):
        library = self.folder / "observer"
        guide = library / "Docs/ResearchPortal/Transfer"
        manifest = review.load(self.folder / "Manifest.json")
        for name in ("Session.ru.md", "Protocol.ru.md", "Observer.ru.md", "Record.ru.md",
                     "Record.json", "Reference.json"):
            file = guide / name
            raw = file.read_bytes()
            self.assertEqual(raw, review.assets.lf((review.TRANSFER / name).read_bytes()))
            digest = review.assets.sha(raw)
            self.assertEqual(digest, manifest["sha256"][file.relative_to(self.folder).as_posix()])
            self.assertEqual(digest, manifest["originals"][file.relative_to(library).as_posix()])
            if name.endswith(".md"):
                for link in re.findall(r"\]\(([^)]+)\)", raw.decode()):
                    rel, _, anchor = link.partition("#")
                    target = (guide / rel).resolve()
                    self.assertTrue(target.is_relative_to(library.resolve()) and target.is_file(), link)
                    if anchor:
                        self.assertIn(f'name="{anchor}"', target.read_text("utf-8"))
        self.assertEqual(review.check_record(review.load(guide / "Record.json"))["form"], "pending")
        note = (guide / "Session.ru.md").read_text("utf-8")
        for label in ("Проба без участника", "Рабочее место исследователя", "новый профиль браузера",
                      "новую копию", "Workspace", "Не возобновляйте", "Не очищайте чужие данные",
                      "Ничего не рассчитывайте", "только один выбранный лист"):
            self.assertIn(label, note)
        for file, labels in (
            ("Packaging/Installer/Wizard/Wizard.cpp", ("Открыть портал с локальным практикумом",)),
            ("Packaging/Installer/Wizard/Start.cpp", ("Практикум готов",)),
            ("App/ResearchPortal/web/index.html", ("Открыть копию Fig5", "Открыть в новом окне")),
            ("App/ResearchPortal/web/dispatch.js", ("Диспетчер на связи", "Запусков пока нет.")),
            ("App/NeuroModeler/NativeQueueDialog.cpp", ("Заданий в рабочей папке", "Подключиться")),
        ):
            target = (review.ROOT / file).read_text("utf-8")
            for label in labels:
                self.assertIn(label, target)
                self.assertIn(label, note)
        summary = review.inspect(self.folder)
        for sheet in review.SHEETS:
            self.assertEqual(summary["reports"]["transfer-" + sheet]["form"], "pending")

    def test_immutable_attachments_and_no_extra_handout(self):
        guide = self.folder / "observer/Docs/ResearchPortal/Transfer"
        for name in ("Session.ru.md", "Protocol.ru.md", "Record.ru.md", "Reference.json", "Record.json"):
            with self.subTest(name=name):
                path = guide / name
                raw = path.read_bytes()
                path.write_bytes(raw + b" ")
                with self.assertRaisesRegex(ValueError, "different material"):
                    review.inspect(self.folder)
                path.write_bytes(raw)
        extra = self.folder / "handouts/F/Reference.json"
        extra.write_bytes((guide / "Reference.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "unexpected file"):
            review.inspect(self.folder)

    def test_unexpected_handout_subdirectory(self):
        (self.folder / "handouts/G/old-session").mkdir()
        with self.assertRaisesRegex(ValueError, "unexpected file"):
            review.inspect(self.folder)

    def test_shared_copy_refused_even_when_bytes_match(self):
        sheet = self.folder / "handouts/F/Participant-F.ru.md"
        # A file linked into another directory could be modified outside the package.
        alias = self.folder.parent / "shared.md"
        try:
            alias.hardlink_to(sheet)
        except (OSError, NotImplementedError):
            self.skipTest("hard links not available")
        with self.assertRaisesRegex(ValueError, "private regular file"):
            review.inspect(self.folder)

    def test_missing_attachment(self):
        (self.folder / "observer/Docs/ResearchPortal/Transfer/Session.ru.md").unlink()
        with self.assertRaisesRegex(ValueError, "file inventory"):
            review.inspect(self.folder)

    def test_incomplete_or_foreign_form(self):
        form = review.template("science", self.data["science"], self.revision)
        row = form["items"]["02.01"]
        for change in (dict(revision="old"), dict(role="methods"), dict(items={}), dict(approved=True),
                       dict(items=dict(form["items"], **{"02.01": dict(row, result="supported")}))):
            with self.assertRaises(ValueError):
                review.coverage(dict(form, **change), "science", self.data["science"], self.revision)
        form.update(reviewer="R01", build="test")
        for result in ("supported", "revise", "unavailable"):
            row.update(result=result, source="fixture", observation="fixture", limits=" ")
            with self.assertRaises(ValueError):
                review.coverage(form, "science", self.data["science"], self.revision)

    def pretend(self, changes):
        original = review.load

        def copy_form(path):
            form = original(path)
            fn = changes.get(path.relative_to(self.folder).as_posix())
            if fn:
                return fn(deepcopy(form))
            return form

        with patch.object(review, "load", side_effect=copy_form):
            return review.inspect(self.folder)

    def test_reviewers_and_adverse_results(self):
        def answer(form):
            form.update(reviewer="R02", build="synthetic")
            row = form["items"]["02.01"]
            row.update(dict.fromkeys(row, "private comment"), result="revise")
            return form

        summary = self.pretend({"methods/Review.json": answer})
        self.assertEqual(summary["reports"]["methods"], {"revise": 1, "pending": 115})
        self.assertNotIn("private comment", json.dumps(summary))
        with self.assertRaisesRegex(ValueError, "specialist"):
            self.pretend({"methods/Review.json": answer, "science/Review.json": answer})

    def test_consent_and_sheet_binding(self):
        def session(form):
            return dict(form, reviewer="R01", build="synthetic", participant="P01", consent=True)

        study = "observer/F/Course.json"
        with self.assertRaisesRegex(ValueError, "consent"):
            self.pretend({study: lambda f: dict(session(f), consent=False)})
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.pretend({study: session, "observer/F/Record.json": lambda _: fixture("F")})
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.pretend({"observer/G/Record.json": lambda _: fixture("F")})
        with self.assertRaisesRegex(ValueError, "repeated"):
            self.pretend({"observer/F/Record.json": lambda _: fixture("F"),
                          "observer/G/Record.json": lambda _: fixture("G")})

    def test_build_declarations(self):
        study = "observer/F/Course.json"
        transfer = "observer/F/Record.json"
        version = "0.0.0.21"
        record = fixture()
        record["setup"].update(Nmsdk=version, build="Release")
        only = self.pretend({transfer: lambda _: record})
        self.assertEqual((only["buildCount"], only["versionCount"]), (1, 1))
        self.assertEqual(only["reports"]["transfer-F"]["courseBuild"], "no-course")
        for label, relation, counts in (
            ("Nmsdk 0.0.0.21 RELEASE", "same-version-mode", (1, 1, 0, 0, False)),
            ("0.0.0.21 Debug", "different-mode", (2, 1, 0, 0, True)),
            ("0.0.0.22 Release", "different-version", (2, 2, 0, 0, False)),
            ("0.0.0.21", "unknown-mode", (2, 1, 0, 1, False)),
            ("private-label", "unknown-version", (2, 1, 1, 0, False)),
        ):
            with self.subTest(relation=relation):
                report = self.pretend({
                    study: lambda f: dict(f, reviewer="R01", participant=record["code"],
                                          consent=True, build=label),
                    transfer: lambda _: record,
                })
                self.assertEqual(report["reports"]["transfer-F"]["courseBuild"], relation)
                self.assertEqual(tuple(report[k] for k in ("buildCount", "versionCount",
                                 "unknownVersions", "unknownModes", "mixedModes")), counts)
                for token in ("R01", record["code"], label, version, "Release", "synthetic"):
                    self.assertNotIn(token, json.dumps(report))

    def test_two_transfers_without_course_and_one_legacy_label(self):
        f, g = fixture("F"), fixture("G")
        g["code"] = "P02"
        f["setup"].update(Nmsdk="1.2.3", build="private-mode")
        g["setup"].update(Nmsdk="1.2.4", build="Debug")
        result = self.pretend({
            "observer/F/Record.json": lambda _: f,
            "observer/G/Record.json": lambda _: g,
            "methods/Review.json": lambda form: dict(form, reviewer="R02", build="1.2.4 Debug"),
            "science/Review.json": lambda form: dict(form, reviewer="R03", build="private-label"),
        })
        self.assertEqual((result["buildCount"], result["versionCount"], result["unknownVersions"],
                          result["unknownModes"], result["mixedModes"]), (3, 2, 1, 1, False))
        for token in ("private-mode", "private-label", "1.2.3", "1.2.4", "P02", "R02", "R03"):
            self.assertNotIn(token, json.dumps(result))

    def test_one_observation_does_not_cover_course(self):
        report = self.pretend({"observer/G/Record.json": lambda _: fixture("G")})["reports"]
        self.assertEqual(report["transfer-G"]["transfer"], "undetermined")
        self.assertEqual(report["course-G"], {"pending": 10})
        self.assertEqual(report["transfer-F"]["form"], "pending")


if __name__ == "__main__":
    unittest.main()
