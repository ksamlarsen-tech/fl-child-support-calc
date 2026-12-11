import json, re, sys, datetime, urllib.request, urllib.error
HTML, MAN = "FL_Child_Support_Calculator.html", "update.json"
FP = ["5.0% 7.5% 9.5% 11.0% 12.0% 12.5%", "at least 20 percent of the overnights", "multiply the amount by 1.5",
      "plus or minus 5 percent", "more than 55 percent", "at least 15 percent or $50"]
rows = [r.split() for r in re.search(r"const DATA=`(.*?)`;", open(HTML, encoding="utf-8").read(), re.S).group(1).strip().split("\n")]
today = datetime.date.today()
text = used = None
if len(sys.argv) > 1:  # test mode: python3 monitor.py saved_page.html
    raw, used = open(sys.argv[1], encoding="utf-8").read(), today.year
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw).replace("&nbsp;", " "))
else:
    for y in (today.year, today.year - 1):
        try:
            req = urllib.request.Request(f"https://www.flsenate.gov/Laws/Statutes/{y}/61.30", headers={"User-Agent": "Mozilla/5.0 statute-monitor"})
            raw = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
            text, used = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw).replace("&nbsp;", " ")), y
            break
        except urllib.error.HTTPError as e:
            if e.code != 404:
                print("HTTP error", e.code); sys.exit(2)
        except Exception as e:
            print("Could not reach flsenate.gov:", e); sys.exit(2)
    if text is None:
        print("Statute page not found"); sys.exit(2)
m = json.load(open(MAN))
if m.get("status") == "stop":
    print("Status is STOP (set by owner); leaving manifest unchanged."); sys.exit(0)
miss = [800 + 50 * i for i, r in enumerate(rows) if f"{800 + 50 * i}.00 {' '.join(r)}" not in text]
bad = [p for p in FP if p not in text]
if not miss and not bad:
    if m.get("status") == "ok" or m.get("auto"):
        m.update(status="ok", auto=False, message="")
    m.update(lastVerified=today.isoformat(), statuteYear=used)
    json.dump(m, open(MAN, "w"), indent=2); print("Statute matches calculator. Manifest updated."); sys.exit(0)
m.update(status="caution", auto=True, message=f"The Florida statute text changed or could not be matched to this calculator's schedule as of {today:%B %d, %Y}. Verification is pending. Do not rely on the figures until confirmed.")
json.dump(m, open(MAN, "w"), indent=2)
print("MISMATCH. Missing rows:", miss[:10], "Missing phrases:", bad); sys.exit(1)
