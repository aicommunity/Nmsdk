"""Архивы читаются с диска, отрицательные пробы изменяют только данные в памяти."""
from copy import deepcopy
import unittest

import science_archive as s


class ScientificWitnesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = s.read(s.ROOT/s.CATALOG)
        cls.data, _, _, cls.inventory = s.catalogs(s.ROOT)
        cls.cards = s.records(cls.book)

    def test_numeric_sources(self):
        report = s.audit(s.ROOT, self.book)
        self.assertIsNone(report["site"])
        self.assertEqual(report["trainingInputChecks"], 131)
        self.assertEqual(report["numberedLabels"], 22)
        self.assertEqual(report["iris"]["bothInAll"], [6,7,8])
        self.assertEqual(report["iris"]["bothInSelection"], [6,8])
        self.assertEqual(report["review"], [], "Проверить формулировки задач")

    def test_raw_clock_and_data(self):
        project = self.data["neuron:variant:Fig5"]
        clock = s.one(s.table(s.ROOT/s.NEURONS/"Reference-Neuron/Clocks.csv"),
                      project=project["path"].rsplit("/",1)[0])
        with self.assertRaisesRegex(ValueError, "сетка времени"):
            s.signals(s.ROOT,"Fig5",project,dict(clock,clock_step_us="124"))
        with self.assertRaisesRegex(ValueError, "целостность DAT"):
            s.signals(s.ROOT,"Fig5",dict(project,control_sha256="0"*64),clock)

    def test_clock_window_and_metrology(self):
        projects,_ = s.project_files(s.ROOT,self.data,self.cards,self.inventory)
        families, actual, _ = s.neuron_archives(s.ROOT,projects,self.data)
        fields = deepcopy(self.book["evidence"])
        subset = {"evidence":{k:fields[k] for k in actual}}
        s.verify_facts(subset,actual)
        # Replacing the complete count by the count on a shorter observation window.
        short = fields["N02Six"]["counts32000"]["SixB.Signal"]
        fields["N02Six"]["fronts"]["SixB.Signal"]["count"] = short
        with self.assertRaisesRegex(ValueError,"N02Six"):
            s.verify_facts(subset,actual)
        # Treating a plot reading as if it were the value from the archived trace.
        subset["evidence"]["N02Six"] = self.book["evidence"]["N02Six"]
        sample = fields["Fig8_S2"]["points"][-1]
        sample["archive"] = sample["graph"]
        with self.assertRaisesRegex(ValueError,"Fig8_S2"):
            s.verify_facts(subset,actual)
        families["Fig5"] = "N02"
        with self.assertRaisesRegex(ValueError,"группа проектов|расхождение связей"):
            s.relations(self.cards,self.data,families)

    def test_same_score_different_answers(self):
        projects,_ = s.project_files(s.ROOT,self.data,self.cards,self.inventory)
        facts = s.iris_archive(s.ROOT,projects,self.data)
        witness = deepcopy(facts)
        # On stage 14 two opposite changes leave the total unchanged.
        witness["IrisOrder"]["changes"] = [c for c in witness["IrisOrder"]["changes"] if c["stage"] != 14]
        with self.assertRaisesRegex(ValueError,"IrisOrder"):
            s.verify_facts({"evidence":witness},facts)

    def test_initial_condition(self):
        projects,_ = s.project_files(s.ROOT,self.data,self.cards,self.inventory)
        projects["structural:variant:Equal-22-A"] = projects["structural:variant:Mixed-22-A"]
        with self.assertRaisesRegex(ValueError,"SynapseResistanceStep"):
            s.training_tables(s.ROOT,projects,self.data,self.cards)


if __name__ == "__main__":
    unittest.main()
