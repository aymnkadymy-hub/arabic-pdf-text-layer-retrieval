from copy import deepcopy
import unittest
from result_contract import check, read_jsonl, strict_json

def fixture():
    cell=dict(n=2,per_work={"W":1.0},by_label={"usable":1.0})
    result=dict(n_pages=3,labels={"usable":2,"broken":1},queries={"QC":2},
                A={"QC":{"P":deepcopy(cell)}},B={"QC":{"P":deepcopy(cell)}})
    rows=[dict(pdf="x",page=i,type="QC",work="W",plabel="usable",
               ranks={"A|P":i,"B|P":i+1}) for i in (1,2)]
    return result,rows
class ContractTests(unittest.TestCase):
    def assert_error(self,code,mutate):
        d,r=fixture();mutate(d,r);out=check(d,r)
        self.assertEqual(out["status"],"FAIL")
        self.assertIn(code,[e["code"] for e in out["errors"]])
    def test_incomplete_visible_coverage(self):
        d,r=fixture();c=check(d,r)
        self.assertEqual(c["status"],"PASS")
        self.assertEqual(c["coverage"]["declared_minus_observed_pages"],1)
        self.assertEqual(c["coverage"]["declared_minus_observed_by_label"],{"usable":0,"broken":1})
    def test_duplicate(self):self.assert_error("DUPLICATE_QUERY",lambda d,r:r.append(deepcopy(r[0])))
    def test_missing_rank(self):self.assert_error("RANK_KEY_SET",lambda d,r:r[0]["ranks"].pop("B|P"))
    def test_extra_rank(self):self.assert_error("RANK_KEY_SET",lambda d,r:r[0]["ranks"].update({"B|OTHER":1}))
    def test_bool_rank(self):self.assert_error("RANK_NOT_POSITIVE_INTEGER",lambda d,r:r[0]["ranks"].update({"A|P":True}))
    def test_zero_rank(self):self.assert_error("RANK_NOT_POSITIVE_INTEGER",lambda d,r:r[0]["ranks"].update({"A|P":0}))
    def test_float_rank(self):self.assert_error("RANK_NOT_POSITIVE_INTEGER",lambda d,r:r[0]["ranks"].update({"A|P":1.0}))
    def test_query_count(self):self.assert_error("QUERY_COUNT",lambda d,r:r.pop())
    def test_pdf_work(self):self.assert_error("PDF_WORK_CONFLICT",lambda d,r:r[1].update(work="Other"))
    def test_page_conflict(self):self.assert_error("PAGE_METADATA_CONFLICT",lambda d,r:(d["queries"].update({"Q8":1}),r.append(dict(r[0],type="Q8",plabel="broken"))))
    def test_label_count(self):self.assert_error("LABEL_COUNT_EXCEEDS_DECLARED",lambda d,r:d["labels"].update({"usable":1,"broken":2}))
    def test_cell_n(self):self.assert_error("CELL_QUERY_COUNT",lambda d,r:d["A"]["QC"]["P"].update(n=1))
    def test_group_keys(self):self.assert_error("CELL_GROUP_SET",lambda d,r:d["A"]["QC"]["P"].update(per_work={}))
    def test_result_labels_sum(self):self.assert_error("DECLARED_LABEL_SUM",lambda d,r:d.update(n_pages=4))
    def test_bad_row(self):self.assert_error("ROW_SHAPE",lambda d,r:r.append(None))
    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):read_jsonl('{"x":{"rank":1,"rank":2}}')
    def test_invalid_constant(self):
        with self.assertRaises(ValueError):strict_json('{"rank":NaN}')
    def test_blank_line(self):
        with self.assertRaises(ValueError):read_jsonl("{}\n\n{}")
