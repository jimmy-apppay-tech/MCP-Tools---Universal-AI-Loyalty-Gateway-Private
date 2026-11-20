import cv2
import numpy as np
from PIL import Image
import io
import os
import sys

from app.services.card_renderer import render_oasis_counter_voucher_pass, render_member_qr_badge

def analyze_barcode_elements(img_gray, y_range):
    roi = img_gray[y_range[0]:y_range[1], :]
    _, thresh = cv2.threshold(roi, 128, 255, cv2.THRESH_BINARY)
    line = thresh[thresh.shape[0]//2, :]
    black_indices = np.where(line < 128)[0]
    if len(black_indices) == 0:
        return 0, 'No bars'
    start, end = black_indices[0], black_indices[-1]
    strip = line[start:end+1]
    runs = []
    cur_val = strip[0]
    for v in strip:
        if v == cur_val:
            continue
        runs.append(cur_val)
        cur_val = v
    runs.append(cur_val)
    return len(runs), f'width={end-start+1}'

# 1. Test Voucher Pass
voucher_pass_buf = render_oasis_counter_voucher_pass(
    brand_name="OASIS",
    member_name="Jimmy Liang",
    member_id="11469",
    reward_id="23775",
    voucher_title="SAMPLE CASH VOUCHER",
    voucher_code="WWTUPNJHSSF",
    expires_at="17 DEC 2026",
    qr_data="https://qrc.tf/r/oasis/0A2BU7/11469-23775/1795056203abcdef"
)

with open("test_rendered_voucher_pass.png", "wb") as f:
    f.write(voucher_pass_buf.getvalue())

v_cv = cv2.imread("test_rendered_voucher_pass.png", 0)
v_elements, v_info = analyze_barcode_elements(v_cv, (120, 200))
v_det = cv2.QRCodeDetector()
v_qr, _, _ = v_det.detectAndDecode(cv2.imread("test_rendered_voucher_pass.png"))

print(f"Rendered Voucher Pass Barcode elements: {v_elements} (Expected: 43 elements for 23775) -> {v_info}")
print(f"Rendered Voucher Pass QR data: {v_qr}")

# 2. Test Member QR Badge
member_badge_buf = render_member_qr_badge(
    brand_name="OASIS",
    member_name="JIMMY LIANG",
    member_id="11469",
    barcode_data="601130516004",
    qr_data="https://qrc.tf/r/oasis/0A2BU7/11469/1795056203abcdef",
    tier_name="TEST SEGMENT",
    wallet_balance=0.0,
    points=0,
    vouchers_count=2,
    logo_path=None # Clean QR without AppPay logo
)

with open("test_rendered_member_pass.png", "wb") as f:
    f.write(member_badge_buf.getvalue())

m_cv = cv2.imread("test_rendered_member_pass.png", 0)
m_elements, m_info = analyze_barcode_elements(m_cv, (180, 260))
m_det = cv2.QRCodeDetector()
m_qr, _, _ = m_det.detectAndDecode(cv2.imread("test_rendered_member_pass.png"))

print(f"Rendered Member Badge Barcode elements: {m_elements} (Expected: 55 elements for 601130516004) -> {m_info}")
print(f"Rendered Member Badge QR data: {m_qr}")
