#!/usr/bin/env python3
import json, os, smtplib, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text       import MIMEText

SMTP_HOST  = 'smtp.gmail.com'
SMTP_PORT  = 587
SMTP_USER  = os.environ['SMTP_USER']
SMTP_PASS  = os.environ['SMTP_PASS']
NOTIFY_TO  = os.environ.get('NOTIFY_TO', SMTP_USER)
BUILD_NUM  = os.environ.get('BUILD_NUMBER', '?')
BUILD_URL  = os.environ.get('BUILD_URL', '#')

# ── Parse results ─────────────────────────────────────────────────────────────
path = 'test-results/results.json'
passed = failed = skipped = total = 0
duration = '0s'
failed_tests = []

if os.path.exists(path):
    data   = json.load(open(path))
    stats  = data.get('stats', {})
    passed  = stats.get('expected', 0)
    failed  = stats.get('unexpected', 0)
    skipped = stats.get('skipped', 0)
    total   = passed + failed + skipped
    ms      = stats.get('duration', 0)
    mins, secs = int(ms // 60000), int((ms % 60000) // 1000)
    duration = f'{mins}m {secs}s' if mins else f'{secs}s'

    def collect(suites):
        for s in suites:
            for spec in s.get('specs', []):
                if not spec.get('ok', True):
                    failed_tests.append((s.get('title', ''), spec.get('title', 'Unknown')))
            collect(s.get('suites', []))
    collect(data.get('suites', []))

pass_rate  = f"{(passed*100)//total}%" if total else "0%"
status     = 'FAILURE' if failed > 0 else 'SUCCESS'
status_clr = '#8B0000' if failed > 0 else '#1a5c1a'
build_date = datetime.datetime.utcnow().strftime('%d %b %Y %H:%M UTC')

# ── Failed rows ───────────────────────────────────────────────────────────────
failed_rows = ''
for i, (file_hint, title) in enumerate(failed_tests):
    label   = title.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
    file_lb = file_hint.replace('tests/','').replace('.spec.ts','')
    border  = 'border-bottom:1px solid #1e1e1e' if i < len(failed_tests)-1 else ''
    failed_rows += f"""
        <tr>
          <td style="padding:14px 40px;font-size:13px;font-family:monospace;{border}">
            <span style="color:#CC0000;font-weight:700;margin-right:12px">{i+1}.</span>
            <span style="color:#e0e0e0">{label}</span>
            <span style="color:#444;font-size:11px;margin-left:10px">[{file_lb}]</span>
          </td>
        </tr>"""

failed_section = f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:28px">
      <tr><td style="background:#8B0000;padding:12px 40px">
        <span style="font-size:11px;font-weight:700;color:#fff;letter-spacing:3px;text-transform:uppercase">Failed Tests</span>
      </td></tr>
      <tr><td style="background:#0d0d0d;border:1px solid #1e1e1e;border-top:none;padding:0">
        <table width="100%" cellpadding="0" cellspacing="0">{failed_rows}</table>
      </td></tr>
    </table>""" if failed > 0 else ''

# ── HTML ──────────────────────────────────────────────────────────────────────
html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#0f0f0f;font-family:'Segoe UI',Helvetica,Arial,sans-serif">

<table width="100%" cellpadding="0" cellspacing="0" style="background:#1a0000;border-bottom:3px solid #8B0000">
  <tr><td style="padding:28px 40px">
    <table width="100%" cellpadding="0" cellspacing="0"><tr>
      <td>
        <div style="font-size:42px;font-weight:900;letter-spacing:10px;color:#CC0000;font-family:Georgia,serif;text-shadow:2px 2px 0 #800000">SLASHER</div>
        <div style="font-size:11px;color:#555;letter-spacing:5px;margin-top:6px;text-transform:uppercase">Automated Test Report</div>
      </td>
      <td style="text-align:right;vertical-align:middle">
        <span style="background:{status_clr};color:#fff;font-size:13px;font-weight:700;letter-spacing:2px;padding:10px 22px;border-radius:20px;text-transform:uppercase">{status}</span>
      </td>
    </tr></table>
  </td></tr>
</table>

<table width="100%" cellpadding="0" cellspacing="0" style="background:#0f0f0f">
  <tr><td style="padding:28px 40px 0 40px">
    <table width="100%" cellpadding="0" cellspacing="0"><tr>
      <td style="text-align:center;padding:28px 16px;background:#0d0d0d;border:1px solid #1e1e1e;border-top:3px solid #33cc33;border-radius:4px">
        <div style="font-size:52px;font-weight:900;color:#33cc33">{passed}</div>
        <div style="font-size:10px;color:#2a5c2a;letter-spacing:3px;text-transform:uppercase;margin-top:10px">PASSED</div>
      </td>
      <td style="width:16px"></td>
      <td style="text-align:center;padding:28px 16px;background:#0d0d0d;border:1px solid #1e1e1e;border-top:3px solid #CC0000;border-radius:4px">
        <div style="font-size:52px;font-weight:900;color:#CC0000">{failed}</div>
        <div style="font-size:10px;color:#5c1a1a;letter-spacing:3px;text-transform:uppercase;margin-top:10px">FAILED</div>
      </td>
      <td style="width:16px"></td>
      <td style="text-align:center;padding:28px 16px;background:#0d0d0d;border:1px solid #1e1e1e;border-top:3px solid #ccaa00;border-radius:4px">
        <div style="font-size:52px;font-weight:900;color:#ccaa00">{skipped}</div>
        <div style="font-size:10px;color:#5c5c1a;letter-spacing:3px;text-transform:uppercase;margin-top:10px">SKIPPED</div>
      </td>
    </tr></table>
  </td></tr>
</table>

<table width="100%" cellpadding="0" cellspacing="0" style="background:#0f0f0f">
  <tr><td style="padding:28px 40px">
    <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:28px">
      <tr><td style="background:#222;padding:12px 40px">
        <span style="font-size:11px;font-weight:700;color:#fff;letter-spacing:3px;text-transform:uppercase">Execution Details</span>
      </td></tr>
      <tr><td style="background:#0d0d0d;border:1px solid #1e1e1e;border-top:none;padding:0 40px">
        <table width="100%" cellpadding="0" cellspacing="0">
          <tr style="border-bottom:1px solid #1e1e1e">
            <td style="padding:13px 0;color:#444;font-size:10px;letter-spacing:2px;text-transform:uppercase;font-family:monospace;width:130px">Pass Rate</td>
            <td style="padding:13px 0;color:#e0e0e0;font-size:13px;font-family:monospace;font-weight:700">{pass_rate}</td>
          </tr>
          <tr style="border-bottom:1px solid #1e1e1e">
            <td style="padding:13px 0;color:#444;font-size:10px;letter-spacing:2px;text-transform:uppercase;font-family:monospace">Duration</td>
            <td style="padding:13px 0;color:#e0e0e0;font-size:13px;font-family:monospace">{duration}</td>
          </tr>
          <tr style="border-bottom:1px solid #1e1e1e">
            <td style="padding:13px 0;color:#444;font-size:10px;letter-spacing:2px;text-transform:uppercase;font-family:monospace">Build</td>
            <td style="padding:13px 0;color:#e0e0e0;font-size:13px;font-family:monospace">#{BUILD_NUM}</td>
          </tr>
          <tr>
            <td style="padding:13px 0;color:#444;font-size:10px;letter-spacing:2px;text-transform:uppercase;font-family:monospace">Run URL</td>
            <td style="padding:13px 0;font-size:13px;font-family:monospace">
              <a href="{BUILD_URL}" style="color:#CC0000">{BUILD_URL}</a>
            </td>
          </tr>
        </table>
      </td></tr>
    </table>

    {failed_section}

  </td></tr>
</table>

<table width="100%" cellpadding="0" cellspacing="0" style="background:#0d0d0d;border-top:1px solid #1e1e1e">
  <tr><td style="padding:20px 40px;text-align:center;font-size:11px;color:#444;font-family:monospace">
    Generated by GitHub Actions on {build_date}
  </td></tr>
</table>

</body></html>"""

# ── Send ──────────────────────────────────────────────────────────────────────
msg = MIMEMultipart('alternative')
msg['Subject'] = f"SLASHER API TEST: {status} (Run #{BUILD_NUM})"
msg['From']    = SMTP_USER
msg['To']      = NOTIFY_TO
msg.attach(MIMEText(html, 'html'))

with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
    s.starttls()
    s.login(SMTP_USER, SMTP_PASS)
    s.sendmail(SMTP_USER, NOTIFY_TO, msg.as_string())

print(f"Email sent → {NOTIFY_TO} | {status} | {passed}/{total} passed")
