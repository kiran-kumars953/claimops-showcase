"""Generate 25 synthetic claims for the extraction benchmark.

Each claim gets a typed claim-form PDF and a scanned-style bill PNG (slightly rotated,
speckle noise, light blur) that has to go through Tesseract OCR. Every 5th claim has a
different patient name on the bill, to test the RULE_005 mismatch check.

Usage (from Python-Service/benchmarks, needs reportlab):
    python generate_samples.py
"""
import json
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "docs")
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

FIRST = ["Ravi", "Ananya", "Mohammed", "Priya", "Arjun", "Lakshmi", "Vikram", "Sneha",
         "Rahul", "Divya", "Suresh", "Meena", "Karthik", "Pooja", "Naveen"]
LAST = ["Kumar", "Rao", "Irfan", "Sharma", "Mehta", "Nair", "Singh", "Iyer", "Reddy",
        "Gowda", "Patil", "Joshi"]
HOSPITALS = ["City Care Hospital", "Apollo Clinic", "Manipal Hospital", "Fortis Healthcare",
             "Sakra Hospital", "Narayana Health"]
DIAGNOSES = ["Fracture of left radius", "Acute appendicitis", "Dengue fever", "Pneumonia",
             "Kidney stones", "Cataract surgery"]


def to_iso(dmy: str) -> str:
    day, month, year = dmy.split("/")
    return f"{year}-{month}-{day}"


def random_name() -> str:
    return f"{random.choice(FIRST)} {random.choice(LAST)}"


def write_claim_form(path, lines):
    pdf = canvas.Canvas(path, pagesize=A4)
    y = 780
    for line in lines:
        pdf.drawString(60, y, line)
        y -= 26
    pdf.save()


def write_scanned_bill(path, lines, font):
    image = Image.new("L", (1400, 900), 245)
    draw = ImageDraw.Draw(image)
    y = 60
    for line in lines:
        draw.text((70, y), line, fill=25, font=font)
        y += 72
    image = image.rotate(random.uniform(-1.5, 1.5), fillcolor=245, expand=False)
    pixels = image.load()
    for _ in range(9000):
        pixels[random.randrange(1400), random.randrange(900)] = random.choice([20, 230])
    image.filter(ImageFilter.GaussianBlur(0.6)).save(path)


def main():
    random.seed(7)
    os.makedirs(DOCS, exist_ok=True)
    font = ImageFont.truetype(FONT_PATH, 30) if os.path.exists(FONT_PATH) else ImageFont.load_default()
    truth = []
    for i in range(25):
        name = random_name()
        hospital = random.choice(HOSPITALS)
        admit_day = random.randint(1, 20)
        discharge_day = admit_day + random.randint(1, 6)
        month = random.randint(1, 12)
        admitted = f"{admit_day:02d}/{month:02d}/2026"
        discharged = f"{discharge_day:02d}/{month:02d}/2026"
        amount = random.randint(8, 250) * 1000
        policy = f"POL-2026-{100 + i:03d}"
        mismatch = i % 5 == 4
        bill_name = random_name() if mismatch else name
        claim_id = f"CLM-B{i:02d}"

        write_claim_form(os.path.join(DOCS, f"{claim_id}_form.pdf"), [
            "HEALTH INSURANCE CLAIM FORM",
            f"Policy Number: {policy}",
            f"Patient Name: {name}",
            f"Hospital Name: {hospital}",
            f"Admission Date: {admitted}",
            f"Discharge Date: {discharged}",
            f"Claimed Amount: {amount:,}",
            "Claim Type: Reimbursement",
        ])
        write_scanned_bill(os.path.join(DOCS, f"{claim_id}_bill.png"), [
            hospital.upper(),
            "DISCHARGE SUMMARY AND FINAL BILL",
            f"Patient Name: {bill_name}",
            f"Hospital Name: {hospital}",
            f"Admission Date: {admitted}",
            f"Discharge Date: {discharged}",
            f"Diagnosis: {random.choice(DIAGNOSES)}",
            f"Bill Number: INV-{5000 + i}",
            f"Bill Date: {discharged}",
            f"Total Bill Amount: {amount:,}",
        ], font)

        truth.append({
            "claim_id": claim_id,
            "mismatch": mismatch,
            "expect": {
                "policy_number": policy,
                "patient_name": name,
                "hospital_name": hospital,
                "admission_date": to_iso(admitted),
                "discharge_date": to_iso(discharged),
                "claimed_amount": amount,
                "final_bill_amount": amount,
                "bill_number": f"INV-{5000 + i}",
            },
        })

    with open(os.path.join(HERE, "truth.json"), "w") as fh:
        json.dump(truth, fh, indent=1)
    print(f"generated {len(truth)} claims in {DOCS}")


if __name__ == "__main__":
    main()
