"""Convert open item receipts to bills in place, API only (no debug Chrome).

    python3 receipt_bills.py              # dry run: list open receipts with the bill/due dates they'd get
    python3 receipt_bills.py --send       # convert all open receipts
    python3 receipt_bills.py 2080 --send  # convert one (receipt Id = billHeader.Id)

getBillObjFromBillId(receipt) -> TypeId 20, IsConvertToBill, BillDate = receipt date, due = + term NetDays -> updateBill.
Xoro ignores SimulatationFlag on updateBill (it converted for real, 2026-12-17), hence the local dry run.
GL: Dr 1300 Inventory / Cr AP Inventory, same as the page's conversion. Apply 1321 prepayments afterwards.
"""
import datetime as dt
import json
import sys

from xoro_api import XoroClient
from xoro_webmethods import WebMethodClient


def as_bill(d, terms):
    """Mutate a receipt object into its bill. Pure (tested below)."""
    h = d["billHeader"]
    assert h["TypeId"] == 10, "not an item receipt: TypeId %s" % h["TypeId"]
    days = int((terms.get(h["PaymentTermId"]) or {}).get("NetDays") or 0)
    due = (dt.datetime.strptime(h["TxnDate"], "%m/%d/%Y") + dt.timedelta(days=days)).strftime("%m/%d/%Y")
    h.update(TypeId=20, IsConvertToBill=True, BillDate=h["TxnDate"], DueDate=due, DueDateString=due)
    d["SimulatationFlag"] = False
    return d


def main(argv):
    send = "--send" in argv
    ids = [a for a in argv if a.isdigit()]
    w = WebMethodClient.from_config()
    if not ids:
        ids = [str(r["billHeader"]["Id"]) for r in XoroClient.from_config().get_item_receipts()
               if r["billHeader"].get("TypeId") == 10 and r["billHeader"].get("StatusName") == "Open"]
    terms = {t["Id"]: t for t in w.call("BillWebMethods", "getDataForBill")["Data"]["PaymentTermList"]}
    for rid in ids:
        d = w.call("BillWebMethods", "getBillObjFromBillId", billId=rid)
        d = as_bill(d.get("Data", d), terms)
        h = d["billHeader"]
        print("%s %s %-30s %s %10.2f  bill %s due %s" % (rid, h["BillNumber"], (h.get("VendorName") or "")[:30],
                                                        h["CurrencyCode"], h["TotalAmt"], h["BillDate"], h["DueDate"]))
        if send:
            w.call("BillWebMethods", "updateBill", billJsonObj=json.dumps(d))
            back = w.call("BillWebMethods", "getBillObjFromBillId", billId=rid)
            print("    -> TypeId %s" % back.get("Data", back)["billHeader"]["TypeId"])
    if not send:
        print("dry run: pass --send to convert")


if __name__ == "__main__":
    _d = {"billHeader": {"TypeId": 10, "PaymentTermId": 1286, "TxnDate": "12/04/2026"}}
    _h = as_bill(_d, {1286: {"NetDays": 30}})["billHeader"]
    assert (_h["TypeId"], _h["BillDate"], _h["DueDate"]) == (20, "12/04/2026", "01/03/2027"), _h
    main(sys.argv[1:])
