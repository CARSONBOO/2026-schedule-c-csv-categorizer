"""Run with python3 -m unittest -v. Synthetic data only."""
import csv, io, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "schedule_c_categorizer.py"


class Starter(unittest.TestCase):
    def run_csv(self, text, *options, reject=False):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, "input.csv")
            out = Path(d, "report.csv")
            src.write_text(text, encoding="utf8")
            if reject:
                out.write_text("previous report")
            proc = subprocess.run([sys.executable, str(SCRIPT), str(src), "--out",
                                   str(out), *options], capture_output=True, text=True)
            if reject:
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("Review", proc.stderr)
                self.assertEqual(out.read_text(), "previous report")
                return
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return list(csv.DictReader(io.StringIO(out.read_text(encoding="utf8"))))

    def test_original_sample(self):
        expected = list(csv.DictReader(io.StringIO((ROOT/"sample_output.csv").read_text())))
        for args in [(), ("--rules", str(ROOT/"rules.csv"))]:
            actual = self.run_csv((ROOT/"sample_bank_export.csv").read_text(), *args)
            if args:  # The custom file intentionally uses shorter line labels.
                for x, y in zip(actual, expected):
                    x.pop("schedule_c_line")
                    y.pop("schedule_c_line")
            self.assertEqual(actual, expected)

    def test_ambiguous(self):
        rows = self.run_csv("Description,Amount\nWIRE TRANSFER FROM ACME CLIENT,750\nZELLE TRANSFER TO VENDOR,-120\nSHELL COMPANY CONSULTING PAYMENT,-200\n")
        self.assertEqual([r["category"] for r in rows], ["Needs Review"] * 3)

    def test_mixed_fee_and_recovery(self):
        header = "Date,Description,Gross,Fee,Net\n"
        payment = "12/01,Stripe payment,100,-3,97\n"
        fee = "12/01,STRIPE FEE,-3,0,-3\n"
        for body in (payment+fee, fee+payment):
            self.run_csv(header+body, reject=True)
        rows = self.run_csv(header+payment)
        self.assertEqual([r["amount"] for r in rows], ["100.00", "-3.00"])

    def test_fee_consistency_and_sign(self):
        h = "Description,Gross,Fee,Net\n"
        for s in ["Stripe,100,2,97","Stripe,100,,97","Stripe,100,-3,","Stripe,NaN,2,98","Stripe,100,3.001,97"]:
            self.run_csv(h+s+"\n", reject=True)
        rows = self.run_csv(h+"Stripe,-100,3,-97\n", "--flip-sign")
        self.assertEqual([r["amount"] for r in rows], ["100.00","-3.00"])
        rows = self.run_csv(h+"Stripe,100,3,97\nStripe,50,3,47\n")
        self.assertEqual([r["amount"] for r in rows], ["100.00","-3.00","50.00","-3.00"])

    def test_separate_credit_and_debit(self):
        rows = self.run_csv("Description,Amount In,Amount Out\nA,20,\nB,,4.75\n")
        self.assertEqual([r["amount"] for r in rows], ["20.00","-4.75"])

    def test_bad_input(self):
        rows = self.run_csv('Description,Amount\nA,"1,23"\nB,NaN\nC,0.005\nD,inf\n')
        self.assertTrue(all(r["category"]=="Needs Review" and r["amount"]=="" for r in rows))
        self.run_csv("Description,Amount,Amount\nX,100,50\n",reject=True)
        self.run_csv("Description,Amount\nX,1,200\n",reject=True)

    def test_incomplete_payment_columns(self):
        for text in ["Description,Amount,Fee\nStripe,100,3\n",
                     "Description,Net Amount,Fee Amount,Gross Amount\nStripe,97,3,100\n",
                     "Description,Amount,Net\nStripe,100,97\n"]:
            self.run_csv(text, reject=True)

    def test_conflicting_signs(self):
        rows = self.run_csv("Description,Amount\nA,+10-\nB,(-4)\nC,(4.25)\n")
        self.assertEqual([x["amount"] for x in rows], ["", "", "-4.25"])
        row, = self.run_csv("Description,Debit,Credit\nA,20,40\n")
        self.assertEqual((row["category"], row["amount"]), ("Needs Review", ""))

    def test_column_selection(self):
        data = "Description,Debit Amount,Credit Amount\nADOBE,45,\nSTRIPE,,200\n"
        self.assertEqual([r["amount"] for r in self.run_csv(data)], ["-45.00", "200.00"])
        data = "Description,Gross,Fee,Net,Shipping and Handling Amount\nStripe,100,-3,97,0\n"
        self.assertEqual([r["amount"] for r in self.run_csv(data)], ["100.00", "-3.00"])
        for data in ("Description,Credit Card\nCLIENT PAYMENT,2500\n",
                     "Description,Amount,Debit,Credit\nSTRIPE,50,90,\n",
                     "Description,Amount,Transaction Amount\nA,10,11\n",
                     "Description,Gross,Fee,Net\nSTRIPE,100,-3,97\nSTRIPE COMMISSION,-3,0,-3\n"):
            self.run_csv(data, reject=True)

    def test_fee_in_service_name(self):
        header = "Description,Gross,Fee,Net\n"
        rows = self.run_csv(header + "Client design fee,100,-3,97\n")
        self.assertEqual([r["amount"] for r in rows], ["100.00", "-3.00"])
        self.run_csv(header + "Stripe,100,3,103\n", reject=True)

    def test_split_reversals_and_empty_padding(self):
        data = "Description,Debit,Credit\nADOBE,-20,\nADOBE,,-20\nADOBE,20,0,\n"
        rows = self.run_csv(data)
        self.assertEqual([r["amount"] for r in rows], ["", "", "-20.00"])
        self.assertEqual([r["category"] for r in rows[:2]], ["Needs Review"] * 2)
        rows = self.run_csv("Description,Amount\nADOBE,-59.99,\n")
        self.assertEqual(rows[0]["amount"], "-59.99")
        self.run_csv("Description,Type,Gross,Fee,Net\nStripe,Payment,100,-3,97\nStripe,stripe_fee,-3,0,-3\n", reject=True)
