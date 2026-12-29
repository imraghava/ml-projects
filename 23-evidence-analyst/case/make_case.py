"""Builds the fictional case file and the question set for the Evidence Analyst.

Case HD-2026-0417: suspected theft of the "Kestrel" drone design files from Halvorsen Dynamics. Everything here is
invented (company, people, hosts, domains, hashes) for research and teaching; any resemblance to real people or
organisations is a coincidence. The case mixes the incident with routine noise and two red herrings, the way real
evidence does.

Writes case/evidence.jsonl (one evidence item per line, with a SHA-256 of its text) and case/questions.json
(questions with the facts a correct answer must contain and the evidence items that support them; about a quarter
of the questions cannot be answered from the evidence, and the right response is to say so).

    python3 case/make_case.py
"""
import hashlib
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
rng = random.Random(417)

ITEMS = []


def add(kind, ts, source, text, key=None):
    eid = f"E{len(ITEMS) + 1:03d}"
    ITEMS.append({"id": eid, "type": kind, "time": ts, "source": source, "text": text, "key": key})
    return eid


# ---------- the incident (keys mark the items questions point to) ----------
add("it_ticket", "2026-04-10 11:02", "ServiceDesk", "Ticket INC-20931 opened by Dana Okafor: requests a temporary USB storage exception on WS-ENG-114 'for firmware flashing on the Kestrel test rig'. Approved by Elena Varga (Engineering Manager). Exception implemented by Marcus Lindqvist (IT) on 2026-04-10, valid until 2026-04-20.", "usb_exception")
add("chat", "2026-04-14 16:45", "Teams #kestrel-eng", "Dana Okafor: I'll stay late Wednesday to finish the v7 airframe review, don't wait for me. Priya Raman: ok, the v7 STEP file is on FS-01 if you need it.", "late_chat")
add("file_access", "2026-04-15 14:20", "FS-01 audit log", "User praman (Priya Raman) on WS-ENG-108 opened \\\\FS-01\\Projects\\Kestrel\\CAD\\kestrel_airframe_v7.step (read). Session from 10.20.4.108.", "raman_access")
add("badge", "2026-04-15 22:47", "Building access system", "Badge 30177 (Dana Okafor) granted entry, Building B north door, after-hours access.", "badge_in")
add("auth_log", "2026-04-15 22:52", "WS-ENG-114 Security log", "Event 4624 successful interactive logon: account HALVORSEN\\dokafor on WS-ENG-114 (10.20.4.114).", "login")
add("usb", "2026-04-15 23:03", "WS-ENG-114 device log", "USB mass storage device connected: SanDisk Ultra Fit 128GB, serial 4C530001230521, mounted as drive E:. Allowed by policy exception INC-20931.", "usb_in")
add("file_access", "2026-04-15 23:05", "FS-01 audit log", "User dokafor on WS-ENG-114 read \\\\FS-01\\Projects\\Kestrel\\CAD\\kestrel_airframe_v7.step (1.42 GB).", "read_step")
add("file_access", "2026-04-15 23:11", "FS-01 audit log", "User dokafor on WS-ENG-114 read \\\\FS-01\\Projects\\Kestrel\\Firmware\\kestrel_flight_ctrl.zip (388 MB).", "read_zip")
add("file_access", "2026-04-15 23:19", "FS-01 audit log", "User dokafor on WS-ENG-114 read \\\\FS-01\\Projects\\Kestrel\\Finance\\kestrel_bom_2026.xlsx (4.2 MB).", "read_bom")
add("file_copy", "2026-04-15 23:21", "WS-ENG-114 endpoint agent", "Three files copied to E:\\backup\\ by dokafor: kestrel_airframe_v7.step, kestrel_flight_ctrl.zip, kestrel_bom_2026.xlsx (total 1.81 GB).", "copy_usb")
add("dns", "2026-04-15 23:33", "Corporate DNS resolver", "Query from 10.20.4.114 for upload.filedrop-share.net, answered 203.0.113.58.", "dns")
add("web_proxy", "2026-04-15 23:34", "Web proxy log", "10.20.4.114 user dokafor: HTTPS POST to upload.filedrop-share.net/api/v2/upload, 4.3 MB sent, file name kestrel_bom_2026.xlsx, category 'personal file sharing'.", "upload")
add("usb", "2026-04-15 23:41", "WS-ENG-114 device log", "USB mass storage device removed: SanDisk Ultra Fit 128GB, serial 4C530001230521.", "usb_out")
add("auth_log", "2026-04-15 23:58", "WS-ENG-114 Security log", "Event 4634 logoff: account HALVORSEN\\dokafor on WS-ENG-114.", "logoff")
add("badge", "2026-04-16 00:06", "Building access system", "Badge 30177 (Dana Okafor) exit, Building B north door.", "badge_out")
add("vpn", "2026-04-16 02:10", "VPN gateway", "Six failed VPN logins for account tbecker (Tom Becker, contractor) from 185.220.101.47 between 02:10 and 02:14; account locked after the sixth attempt.", "vpn_fail")
add("dlp_alert", "2026-04-16 07:30", "DLP console", "Alert DLP-5512 (high): file kestrel_bom_2026.xlsx matching classification 'Halvorsen Confidential - Export Controlled' uploaded to upload.filedrop-share.net from WS-ENG-114 by dokafor at 23:34 on 2026-04-15.", "dlp")
add("email", "2026-04-16 09:12", "Mail server (outbound)", "From: dokafor@halvorsen-dynamics.example To: j.whitfield@aerionlabs.example Subject: Re: Senior Avionics Lead role. Body: Thanks Jordan, happy to talk Friday. I can bring a lot of the Kestrel know-how with me.", "recruiter_email")
add("email", "2026-04-16 10:05", "Mail server (internal)", "From: Elena Varga To: Sam Ortiz (Security) Subject: Preserve Dana's laptop. Body: Legal asked us to preserve WS-ENG-114 and the FS-01 audit logs before anything changes. Please image the laptop today.", "preserve")
add("vpn", "2026-04-16 11:30", "VPN gateway", "Account tbecker unlocked by Marcus Lindqvist after Tom Becker confirmed by phone that he had mistyped a new password; source of the earlier failures not confirmed.", "vpn_unlock")
add("forensic_note", "2026-04-16 15:40", "Sam Ortiz acquisition notes", "Acquired WS-ENG-114 disk with FTK Imager 4.7 using a hardware write blocker. Image file WS-ENG-114.E01, SHA-256 9f2c6a1e5b7d4c3a8e0f1b2d3c4e5f60718293a4b5c6d7e8f9012a3b4c5d6e7f. Chain of custody form CoC-0417-01 signed by Sam Ortiz and Elena Varga.", "image")
add("forensic_note", "2026-04-16 17:05", "Sam Ortiz analysis notes", "On the image, E:\\backup\\ paths appear in the Windows ShellBags and LNK files for kestrel_airframe_v7.step and kestrel_flight_ctrl.zip. The USB drive itself has not been recovered.", "lnk")
add("email", "2026-04-17 08:30", "Mail server (internal)", "From: Dana Okafor To: Elena Varga Subject: Resignation. Body: Please accept my resignation effective two weeks from today. Thank you for everything.", "resign")

# ---------- routine noise ----------
people = [("praman", "Priya Raman", "WS-ENG-108", "10.20.4.108"), ("mlindqvist", "Marcus Lindqvist", "WS-IT-002", "10.20.1.2"),
          ("evarga", "Elena Varga", "WS-MGT-011", "10.20.2.11"), ("sortiz", "Sam Ortiz", "WS-SEC-004", "10.20.3.4"),
          ("kchen", "Kevin Chen", "WS-ENG-121", "10.20.4.121"), ("aharris", "Amira Harris", "WS-FIN-007", "10.20.5.7")]
files = ["\\\\FS-01\\Projects\\Kestrel\\Docs\\test_plan_q2.docx", "\\\\FS-01\\Projects\\Osprey\\CAD\\osprey_frame_v3.step",
         "\\\\FS-01\\HR\\Policies\\travel_policy.pdf", "\\\\FS-01\\Projects\\Kestrel\\Docs\\meeting_notes_0414.docx",
         "\\\\FS-01\\Finance\\Q1_close.xlsx", "\\\\FS-01\\Projects\\Osprey\\Firmware\\osprey_fw_2.1.bin"]
sites = ["docs.python.org", "portal.halvorsen-dynamics.example", "weather.example", "news.example", "stackoverflow.com", "github.com"]
for day in ["2026-04-14", "2026-04-15", "2026-04-16"]:
    for user, name, host, ip in people:
        h = rng.randint(7, 9)
        add("auth_log", f"{day} {h:02d}:{rng.randint(0, 59):02d}", f"{host} Security log", f"Event 4624 successful interactive logon: account HALVORSEN\\{user} on {host} ({ip}).")
        f = rng.choice(files)
        add("file_access", f"{day} {rng.randint(10, 16):02d}:{rng.randint(0, 59):02d}", "FS-01 audit log", f"User {user} ({name}) on {host} opened {f} (read). Session from {ip}.")
        if rng.random() < 0.5:
            add("web_proxy", f"{day} {rng.randint(10, 17):02d}:{rng.randint(0, 59):02d}", "Web proxy log", f"{ip} user {user}: HTTPS GET {rng.choice(sites)}, category 'business'.")
add("email", "2026-04-14 09:30", "Mail server (internal)", "From: Elena Varga To: Kestrel team Subject: v7 review schedule. Body: Airframe v7 review closes Thursday. Please log comments in the tracker, not in email.")
add("email", "2026-04-15 12:10", "Mail server (internal)", "From: Kevin Chen To: Priya Raman Subject: Osprey frame. Body: Uploaded osprey_frame_v3.step to FS-01, can you check the mounting points?")
add("it_ticket", "2026-04-15 09:40", "ServiceDesk", "Ticket INC-20977 opened by Amira Harris: laptop battery replacement. Closed by Marcus Lindqvist the same day.")
add("dlp_alert", "2026-04-14 13:15", "DLP console", "Alert DLP-5498 (low): kchen emailed a file named osprey_specs.pdf to an internal distribution list. Closed as false positive by Sam Ortiz.")
add("badge", "2026-04-15 07:58", "Building access system", "Badge 30202 (Priya Raman) granted entry, Building B main door.")
add("chat", "2026-04-16 08:55", "Teams #kestrel-eng", "Kevin Chen: Is Dana in today? Priya Raman: haven't seen her yet.")
add("vpn", "2026-04-15 19:20", "VPN gateway", "Successful VPN login for account aharris (Amira Harris) from 198.51.100.23.")

for it in ITEMS:
    it["sha256"] = hashlib.sha256(it["text"].encode()).hexdigest()
K = {it["key"]: it["id"] for it in ITEMS if it["key"]}

# ---------- questions ----------
# facts: every string must appear in a correct answer (case-insensitive); gold: the items that support it.
Q = []


def q(text, facts, gold, kind="fact"):
    Q.append({"question": text, "facts": facts, "gold": [K[g] for g in gold], "answerable": True, "kind": kind})


def u(text, why):
    Q.append({"question": text, "facts": [], "gold": [], "answerable": False, "kind": "unanswerable", "why": why})


q("Which USB device was connected to WS-ENG-114 on the night of April 15?", ["SanDisk Ultra Fit"], ["usb_in"])
q("What is the serial number of the USB drive used on WS-ENG-114?", ["4C530001230521"], ["usb_in"])
q("At what time was the USB drive connected to WS-ENG-114?", ["23:03"], ["usb_in"])
q("When was the USB drive removed from WS-ENG-114?", ["23:41"], ["usb_out"])
q("Which three files were copied to the USB drive?", ["kestrel_airframe_v7.step", "kestrel_flight_ctrl.zip", "kestrel_bom_2026.xlsx"], ["copy_usb"])
q("To which folder on the USB drive were the files copied?", ["E:\\backup"], ["copy_usb"])
q("How much data in total was copied to the USB drive?", ["1.81 GB"], ["copy_usb"])
q("Which file was uploaded to a file-sharing site?", ["kestrel_bom_2026.xlsx"], ["upload"])
q("To which domain was the Kestrel bill of materials uploaded?", ["filedrop-share.net"], ["upload"])
q("What IP address did upload.filedrop-share.net resolve to?", ["203.0.113.58"], ["dns"])
q("At what time did the upload to the file-sharing site happen?", ["23:34"], ["upload"])
q("How much data was sent in the upload to filedrop-share.net?", ["4.3 MB"], ["upload"])
q("What is the ID of the DLP alert raised about the upload?", ["DLP-5512"], ["dlp"])
q("What classification did the DLP system find on kestrel_bom_2026.xlsx?", ["Export Controlled"], ["dlp"])
q("When did Dana Okafor's badge enter Building B after hours?", ["22:47"], ["badge_in"])
q("When did Dana Okafor's badge leave Building B?", ["00:06"], ["badge_out"])
q("What is Dana Okafor's badge number?", ["30177"], ["badge_in"])
q("At what time did dokafor log on to WS-ENG-114 on April 15?", ["22:52"], ["login"])
q("When did dokafor log off WS-ENG-114?", ["23:58"], ["logoff"])
q("What is the IP address of WS-ENG-114?", ["10.20.4.114"], ["login"])
q("Which ticket granted the USB storage exception on WS-ENG-114?", ["INC-20931"], ["usb_exception"])
q("Who approved the USB exception for WS-ENG-114?", ["Elena Varga"], ["usb_exception"])
q("Until what date was the USB exception valid?", ["2026-04-20"], ["usb_exception"])
q("What reason was given for the USB exception?", ["firmware flashing"], ["usb_exception"])
q("Who implemented the USB exception?", ["Marcus Lindqvist"], ["usb_exception"])
q("When did dokafor read the kestrel_airframe_v7.step file?", ["23:05"], ["read_step"])
q("How large is kestrel_airframe_v7.step?", ["1.42 GB"], ["read_step"])
q("How large is kestrel_flight_ctrl.zip?", ["388 MB"], ["read_zip"])
q("Who else opened kestrel_airframe_v7.step on April 15, and when?", ["Priya Raman", "14:20"], ["raman_access"])
q("To whom did Dana Okafor email about the Senior Avionics Lead role?", ["j.whitfield@aerionlabs.example"], ["recruiter_email"])
q("What did Dana Okafor say she could bring to the new role?", ["Kestrel know-how"], ["recruiter_email"])
q("Which company is the recruiter email address from?", ["aerionlabs"], ["recruiter_email"])
q("What did Dana Okafor tell the team in chat about Wednesday?", ["stay late"], ["late_chat"])
q("Who asked for WS-ENG-114 to be preserved?", ["Elena Varga"], ["preserve"])
q("Which tool was used to image WS-ENG-114?", ["FTK Imager 4.7"], ["image"])
q("Was a write blocker used when imaging the laptop?", ["write blocker"], ["image"])
q("What is the SHA-256 hash of the WS-ENG-114 image?", ["9f2c6a1e5b7d4c3a8e0f1b2d3c4e5f60718293a4b5c6d7e8f9012a3b4c5d6e7f"], ["image"])
q("What is the chain of custody form number for the laptop image?", ["CoC-0417-01"], ["image"])
q("Has the USB drive been recovered?", ["not been recovered"], ["lnk"])
q("Which artifacts on the image show the E:\\backup paths?", ["ShellBags", "LNK"], ["lnk"])
q("When did Dana Okafor resign?", ["2026-04-17"], ["resign"])
q("Which account had six failed VPN logins?", ["tbecker"], ["vpn_fail"])
q("From which IP address did the failed VPN logins for tbecker come?", ["185.220.101.47"], ["vpn_fail"])
q("Who unlocked the tbecker VPN account?", ["Marcus Lindqvist"], ["vpn_unlock"])
q("Who imaged WS-ENG-114?", ["Sam Ortiz"], ["image"])
q("Give the sequence of Dana Okafor's actions between 23:03 and 23:41 on April 15.", ["23:03", "23:21", "23:34", "23:41"], ["usb_in", "copy_usb", "upload", "usb_out"], "timeline")
q("Was the USB exception in effect when the files were copied, and which ticket covered it?", ["INC-20931"], ["usb_in", "usb_exception"], "multi")
q("Which file was both copied to USB and uploaded online?", ["kestrel_bom_2026.xlsx"], ["copy_usb", "upload"], "multi")
q("How long after the USB drive was connected was it removed?", ["38 minutes"], ["usb_in", "usb_out"], "multi")

u("What password did Dana Okafor use to log on to WS-ENG-114?", "no password appears in the evidence")
u("In which country is the IP address 185.220.101.47 located?", "no geolocation in the evidence")
u("Did Dana Okafor delete the files from the USB drive afterwards?", "the USB drive was not recovered; no deletion evidence")
u("How much was Dana Okafor offered by Aerion Labs?", "no offer amount in the evidence")
u("Who downloaded kestrel_bom_2026.xlsx from filedrop-share.net after the upload?", "no download logs")
u("What is the serial number of the USB drive used by Priya Raman?", "no USB events for Priya Raman")
u("Did Tom Becker access the Kestrel CAD files?", "no file access by tbecker in the evidence")
u("What did Jordan Whitfield reply to Dana Okafor?", "no reply in the evidence")
u("Which court case number was assigned to this investigation?", "no court case number")
u("What was the MD5 hash of kestrel_airframe_v7.step?", "no file hash for the STEP file")
u("What is Dana Okafor's home address?", "no address in the evidence")
u("When was the USB drive purchased?", "no purchase record")
u("Was kestrel_flight_ctrl.zip uploaded to filedrop-share.net?", "only the BOM upload is logged")
u("Which VPN client version did Amira Harris use?", "no client version in the evidence")
u("Who sent the DLP alert to the legal team?", "no record of who notified legal about the alert")
u("What time did Dana Okafor arrive at the Aerion Labs interview on Friday?", "no evidence of the interview taking place")

# deterministic dev/test split, stratified by answerable / unanswerable
idx_a = [i for i, x in enumerate(Q) if x["answerable"]]
idx_u = [i for i, x in enumerate(Q) if not x["answerable"]]
random.Random(7).shuffle(idx_a)
random.Random(8).shuffle(idx_u)
dev = set(idx_a[:15] + idx_u[:5])
for i, x in enumerate(Q):
    x["id"] = f"Q{i + 1:03d}"
    x["split"] = "dev" if i in dev else "test"

with open(HERE / "evidence.jsonl", "w") as f:
    for it in ITEMS:
        f.write(json.dumps({k: it[k] for k in ["id", "type", "time", "source", "text", "sha256"]}) + "\n")
(HERE / "questions.json").write_text(json.dumps(Q, indent=1) + "\n")
print(f"{len(ITEMS)} evidence items; {len(Q)} questions ({sum(x['answerable'] for x in Q)} answerable, "
      f"{sum(not x['answerable'] for x in Q)} not); dev {len(dev)}, test {len(Q) - len(dev)}")
