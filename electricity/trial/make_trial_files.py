"""
Step 6: makes the empty Excel sheet and the one-page request for the trial with 10 to 20 families.

It never overwrites a sheet that is already there, because it may hold real readings. Run:
    electricity/.venv/Scripts/python.exe electricity/trial/make_trial_files.py
"""
from datetime import date
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
CITIES = "Islamabad,Karachi,Lahore,Multan,Peshawar,Skardu"
# Column title, width, kind of cell, example. check_trial.py reads the columns by these titles.
COLUMNS = [("Ghar", 8, "text", "MISAAL"), ("Ijazat", 9, "yes", "haan"), ("Sheher", 13, "city", "Lahore"),
           ("Pichle mahine ke units", 12, "number", 150), ("Pichle 6 mahine sab 200 ya kam", 14, "yes", "haan"),
           ("Load kW", 8, "number", 1), ("Shuru: tareekh", 13, "date", date(2027, 1, 5)), ("Shuru: reading", 11, "number", 4512),
           ("Din 7: tareekh", 13, "date", date(2027, 1, 12)), ("Din 7: reading", 11, "number", 4548),
           ("Din 10: tareekh", 13, "date", date(2027, 1, 15)), ("Din 10: reading", 11, "number", 4563),
           ("Din 17: tareekh", 13, "date", date(2027, 1, 22)), ("Din 17: reading", 11, "number", 4600),
           ("Din 20: tareekh", 13, "date", date(2027, 1, 25)), ("Din 20: reading", 11, "number", 4615),
           ("Aakhir: tareekh", 13, "date", date(2027, 2, 4)), ("Aakhir: reading", 11, "number", 4668)]
HELP = ["Trial ki readings",
        "Peele khane bharein. Safed khane (kul din, kul units) khud ban jate hain.",
        "Har ghar ka sirf code likhein: H01, H02. Naam, pata, phone number ya meter number kahin na likhein.",
        "Pehle ijazat lein aur 'Ijazat' mein haan likhein. Jis ghar mein haan nahi, us ka hisaab nahi hoga.",
        "Har ghar ki 6 readings: shuru, din 7, din 10, din 17, din 20 aur 30 din baad. Sirf poore units, point ke baad wala hissa nahi.",
        "Din 7 aur 10 ke darmiyan, aur din 17 aur 20 ke darmiyan 3 din hone chahiyen. Ek do din aage peeche ho to asli tareekh likhein.",
        "Agar sheher list mein nahi to wo chunein jis ka mausam milta julta ho.",
        "'MISAAL' wali line sirf namoona hai, banayi hui hai. Hisaab mein nahi aati.",
        "Mahina poora hone par file band karein aur ye chalayen: electricity/.venv/Scripts/python.exe electricity/trial/check_trial.py"]


def sheet(path, homes=20):
    book = Workbook()
    info, s = book.active, book.create_sheet("Readings")
    info.title = "Pehle parhein"
    info.column_dimensions["A"].width = 110
    for i, line in enumerate(HELP, 1):
        info.cell(i, 1, line).font = Font(name="Arial", size=14 if i == 1 else 11, bold=i == 1)
        info.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top")
    titles = [c[0] for c in COLUMNS] + ["Kul din", "Kul units"]
    start, end = (get_column_letter(titles.index(f"{t}: tareekh") + 1) for t in ("Shuru", "Aakhir"))
    first, last = (get_column_letter(titles.index(f"{t}: reading") + 1) for t in ("Shuru", "Aakhir"))
    for col, title in enumerate(titles, 1):
        cell = s.cell(1, col, title)
        cell.font, cell.fill = Font(name="Arial", bold=True, color="FFFFFF"), PatternFill("solid", fgColor="14252D")
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        s.column_dimensions[get_column_letter(col)].width = COLUMNS[col - 1][1] if col <= len(COLUMNS) else 9
    for row in range(2, homes + 3):
        for col, (_, _, kind, example) in enumerate(COLUMNS, 1):
            cell = s.cell(row, col, example if row == 2 else f"H{row - 2:02d}" if col == 1 else None)
            cell.font = Font(name="Arial", italic=row == 2, color="7F7F7F" if row == 2 else "0000FF" if col > 1 else "000000")
            cell.number_format = "dd-mmm-yyyy" if kind == "date" else "0" if kind == "number" else "@"
            if row > 2 and col > 1:
                cell.fill = PatternFill("solid", fgColor="FFF9C4")
        for col, a, b in ((len(COLUMNS) + 1, start, end), (len(COLUMNS) + 2, first, last)):
            cell = s.cell(row, col, f'=IF(AND({a}{row}<>"",{b}{row}<>""),{b}{row}-{a}{row},"")')
            cell.font, cell.number_format = Font(name="Arial"), "0"
    for col, (_, _, kind, _) in enumerate(COLUMNS, 1):
        rule = {"yes": DataValidation(type="list", formula1='"haan,nahi"'), "city": DataValidation(type="list", formula1=f'"{CITIES}"'),
                "date": DataValidation(type="date", operator="greaterThan", formula1="46000"),
                "number": DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0")}.get(kind)
        if rule:
            rule.allow_blank, rule.showErrorMessage = True, True
            rule.error = {"date": "Tareekh likhein, jaise 05-Jan-2027", "number": "Sirf poora number likhein"}.get(kind, "List mein se chunein")
            letter = get_column_letter(col)
            rule.add(f"{letter}2:{letter}{homes + 2}")
            s.add_data_validation(rule)
    s.row_dimensions[1].height = 48
    s.freeze_panes = "B3"
    s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight = "landscape", 1, 0
    s.sheet_properties.pageSetUpPr.fitToPage = True
    book.save(path)


REQUEST = [
    ("h", "Bijli ke units ka andaza: kya aap hamari madad karenge?"),
    ("p", "Assalam-o-alaikum. Ye university ke machine learning course ka ek project hai. Is mein ek page banaya gaya hai jo mahine "
          "ke beech mein batata hai ke mahine ke aakhir tak kitne units aur kitna bill ho sakta hai. Hum dekhna chahte hain ke ye asli "
          "gharon mein kitna sahi hai."),
    ("s", "Aap se kya chahiye"),
    ("b", "Ek mahine mein 6 dafa meter ki reading: shuru mein, din 7, 10, 17, 20 aur 30 din baad. Har dafa 1 minute."),
    ("b", "Pichle mahine ke units, sheher, sanctioned load, aur ye ke pichle 6 mahinon mein har bill 200 units ya kam tha ya nahi."),
    ("s", "Kya nahi likha jayega"),
    ("b", "Aap ka naam, pata, phone number aur meter number. Aap ke ghar ka sirf ek code hoga, jaise H07."),
    ("b", "Bill ki tasveer na bhejein. Sirf number bata dein."),
    ("s", "Aap ka haq"),
    ("b", "Hissa lena aap ki marzi hai. Aap kisi bhi waqt chhor sakte hain, aur kahein to aap ki readings mita di jayengi."),
    ("b", "Readings sirf is course ke project mein use hongi. Report mein sirf sab gharon ka mila jula nateeja hoga."),
    ("b", "Andaza ghalat ho sakta hai. Asli bill bijli ki company ka hi maana jayega."),
    ("s", "Jawab"),
    ("p", "Agar aap razi hain to bas itna keh dein ya likh dein: \u201cHaan, main razi hoon.\u201d Dastakhat ki zaroorat nahi."),
]


def request(path):
    doc = Document()
    page = doc.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = page.top_margin = page.bottom_margin = Cm(2.3)
    for name, size, before, after in (("Normal", 11.5, 0, 7), ("Title", 20, 0, 12), ("Heading 2", 14, 12, 4), ("List Bullet", 11.5, 0, 4)):
        style = doc.styles[name]
        style.font.name, style.font.size = "Arial", Pt(size)
        style.element.rPr.rFonts.attrib.clear()                 # the theme font would win over Arial
        style.font.name = "Arial"
        style.paragraph_format.space_before, style.paragraph_format.space_after = Pt(before), Pt(after)
    for kind, line in REQUEST:
        doc.add_paragraph(line, {"h": "Title", "p": "Normal", "s": "Heading 2", "b": "List Bullet"}[kind])
    doc.settings.element.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}zoom").set(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}percent", "100")                 # Word expects it
    doc.save(path)


if __name__ == "__main__":
    for path, make in ((HERE / "readings.xlsx", sheet), (HERE / "ijazat.docx", request)):
        if path.suffix == ".xlsx" and path.exists():
            print(f"{path.name} is already there and was not changed")
        else:
            make(path)
            print(f"{path.name} written")
