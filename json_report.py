import json


def write_json_report(page_data, filename="report.json"):
    pages = sorted(page_data.values(), key=lambda p: p["url"])
    opened = open(filename, "w", encoding="utf-8")
    file = json.dump(pages, opened, indent=2)
    return file