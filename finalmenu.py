"""
Single-file Streamlit Menu App
Sections: Python | Linux | Docker | AWS
Put this file in a folder, create a .env (example below), install requirements and run:
    streamlit run app.py

The app is defensive: optional features that need heavy deps or credentials
will show clear instructions/errors instead of crashing.
"""

import os
import io
import shlex
import subprocess
import json
import time
from typing import Dict, Any

import streamlit as st

# Optional libs imported lazily where needed
try:
    import psutil
except Exception:
    psutil = None

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = ImageDraw = ImageFont = None

try:
    import requests
    from bs4 import BeautifulSoup
except Exception:
    requests = None
    BeautifulSoup = None

try:
    import boto3
    from botocore.exceptions import ClientError
except Exception:
    boto3 = None
    ClientError = Exception

# Twilio optional
try:
    from twilio.rest import Client as TwilioClient
except Exception:
    TwilioClient = None

# pywhatkit optional
try:
    import pywhatkit
except Exception:
    pywhatkit = None

# face swap optional (heavy)
try:
    import face_recognition
    import numpy as np
    import cv2
except Exception:
    face_recognition = None

# google search fallback
try:
    from googlesearch import search as googlesearch_search
except Exception:
    googlesearch_search = None

# load .env if python-dotenv installed
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

st.set_page_config(page_title="Menu App — Python|Linux|Docker|AWS", layout="wide")
st.title("Menu App — Python | Linux | Docker | AWS")
st.sidebar.title("Sections")
section = st.sidebar.selectbox("Choose section", ["Python", "Linux", "Docker", "AWS"])
st.sidebar.markdown("---")
st.sidebar.caption("Credentials: put keys in environment variables or .env")

# -------------- Utility helpers --------------

def safe_run_cmd(cmd: str, timeout: int = 30) -> Dict[str, Any]:
    """Run a shell command safely and return dict with output."""
    try:
        result = subprocess.run(shlex.split(cmd), capture_output=True, text=True, timeout=timeout)
        return {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
    except subprocess.TimeoutExpired:
        return {"error": f"Command timed out after {timeout}s"}
    except Exception as e:
        return {"error": str(e)}

def bytes_to_image_bytes(buf: io.BytesIO):
    buf.seek(0)
    return buf.read()

# -------------- Python tasks --------------

def py_read_ram():
    if psutil is None:
        st.error("psutil not installed. Install it (`pip install psutil`).")
        return
    mem = psutil.virtual_memory()
    st.json({
        "total": mem.total,
        "available": mem.available,
        "used": mem.used,
        "percent": mem.percent
    })

def py_send_email_smtp_ui():
    st.write("Send email via SMTP (e.g., Gmail SMTP with app password).")
    smtp_server = st.text_input("SMTP server", value=os.getenv("SMTP_SERVER", "smtp.gmail.com"))
    smtp_port = st.number_input("SMTP port", value=int(os.getenv("SMTP_PORT", 587)))
    smtp_user = st.text_input("SMTP user (email)", value=os.getenv("SMTP_USER", ""))
    smtp_pass = st.text_input("SMTP password / app password", value=os.getenv("SMTP_PASS", ""), type="password")
    to_email = st.text_input("To email")
    subject = st.text_input("Subject", "Hello from Streamlit")
    body = st.text_area("Body", "This is a test email.")
    if st.button("Send Email (SMTP)"):
        if not smtp_user or not smtp_pass or not to_email:
            st.error("Provide SMTP_USER, SMTP_PASS and To address.")
            return
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            msg = MIMEMultipart()
            msg["From"] = smtp_user
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))
            server = smtplib.SMTP(smtp_server, int(smtp_port))
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, to_email, msg.as_string())
            server.quit()
            st.success("Email sent (SMTP).")
        except Exception as e:
            st.error(f"Failed to send email: {e}")

def py_whatsapp_web_ui():
    st.write("Send WhatsApp via pywhatkit (opens browser tab and uses WhatsApp Web). Requires local browser and QR login.")
    if pywhatkit is None:
        st.error("pywhatkit not installed. Install with `pip install pywhatkit` and ensure a browser is available.")
        return
    to = st.text_input("To (full phone with country code, e.g. +919XXXXXXXXX)")
    msg = st.text_area("Message", "Hello from Streamlit")
    if st.button("Send WhatsApp (web)"):
        try:
            # sendwhatmsg_instantly uses the browser — will open and require QR if not logged in
            pywhatkit.sendwhatmsg_instantly(to, msg, wait_time=10, tab_close=True)
            st.success("Triggered WhatsApp send via browser. Check opened tab.")
        except Exception as e:
            st.error(f"pywhatkit error: {e}")

def py_whatsapp_twilio_ui():
    st.write("Send WhatsApp via Twilio (requires Twilio WhatsApp enabled).")
    sid = st.text_input("TWILIO_ACCOUNT_SID", value=os.getenv("TWILIO_ACCOUNT_SID", ""))
    token = st.text_input("TWILIO_AUTH_TOKEN", value=os.getenv("TWILIO_AUTH_TOKEN", ""), type="password")
    from_wh = st.text_input("From (twilio whatsapp sender, e.g. whatsapp:+1415...)", value=os.getenv("TWILIO_WHATSAPP_FROM", ""))
    to_wh = st.text_input("To (whatsapp:+91...)")
    msg = st.text_area("Message", "Hello via Twilio WhatsApp")
    if st.button("Send WhatsApp (Twilio)"):
        if TwilioClient is None:
            st.error("twilio not installed. `pip install twilio`")
            return
        if not sid or not token or not from_wh or not to_wh:
            st.error("Provide Twilio SID, token, from and to numbers.")
            return
        try:
            client = TwilioClient(sid, token)
            m = client.messages.create(body=msg, from_=from_wh, to=to_wh)
            st.success(f"Sent — SID {m.sid}")
        except Exception as e:
            st.error(f"Twilio error: {e}")

def py_send_sms_twilio_ui():
    st.write("Send SMS via Twilio")
    sid = st.text_input("TWILIO_ACCOUNT_SID_SMS", value=os.getenv("TWILIO_ACCOUNT_SID", ""))
    token = st.text_input("TWILIO_AUTH_TOKEN_SMS", value=os.getenv("TWILIO_AUTH_TOKEN", ""), type="password")
    from_n = st.text_input("From (Twilio number)", value=os.getenv("TWILIO_FROM", ""))
    to_n = st.text_input("To (phone number)")
    msg = st.text_area("Message", "Hello from Twilio")
    if st.button("Send SMS (Twilio)"):
        if TwilioClient is None:
            st.error("twilio not installed. `pip install twilio`")
            return
        if not sid or not token or not from_n or not to_n:
            st.error("Provide Twilio credentials and numbers.")
            return
        try:
            client = TwilioClient(sid, token)
            m = client.messages.create(body=msg, from_=from_n, to=to_n)
            st.success(f"SMS sent — SID {m.sid}")
        except Exception as e:
            st.error(f"Twilio error: {e}")

def py_make_call_twilio_ui():
    st.write("Make a phone call via Twilio (TwiML URL required).")
    sid = st.text_input("TWILIO_ACCOUNT_SID_CALL", value=os.getenv("TWILIO_ACCOUNT_SID", ""))
    token = st.text_input("TWILIO_AUTH_TOKEN_CALL", value=os.getenv("TWILIO_AUTH_TOKEN", ""), type="password")
    from_n = st.text_input("From (Twilio number)", value=os.getenv("TWILIO_FROM", ""))
    to_n = st.text_input("To (phone number)")
    twiml = st.text_input("TwiML URL (public)", value="http://demo.twilio.com/docs/voice.xml")
    if st.button("Make Call"):
        if TwilioClient is None:
            st.error("twilio not installed.")
            return
        if not sid or not token or not from_n or not to_n:
            st.error("Provide Twilio credentials and numbers.")
            return
        try:
            client = TwilioClient(sid, token)
            call = client.calls.create(url=twiml, to=to_n, from_=from_n)
            st.success(f"Call initiated — SID {call.sid}")
        except Exception as e:
            st.error(f"Twilio error: {e}")

def py_google_search_ui():
    st.write("Simple Google search + fetch (best-effort).")
    query = st.text_input("Search query", "Python memory usage")
    n = st.number_input("Max results", min_value=1, max_value=10, value=3)
    if st.button("Search"):
        if googlesearch_search is None and requests is None:
            st.error("Neither googlesearch nor requests available. Install `googlesearch-python` or `requests`.")
            return
        results = []
        try:
            if googlesearch_search:
                for url in googlesearch_search(query, num_results=n):
                    results.append(url)
            else:
                # fallback: parse google result page (fragile)
                headers = {"User-Agent": "Mozilla/5.0"}
                r = requests.get(f"https://www.google.com/search?q={requests.utils.requote_uri(query)}", headers=headers, timeout=10)
                soup = BeautifulSoup(r.text, "html.parser")
                for a in soup.select("a"):
                    href = a.get("href")
                    if href and "/url?q=" in href:
                        u = href.split("/url?q=")[1].split("&sa=")[0]
                        results.append(u)
                        if len(results) >= n:
                            break
            for u in results:
                st.write(u)
                try:
                    r = requests.get(u, timeout=8, headers={"User-Agent":"Mozilla/5.0"})
                    txt = BeautifulSoup(r.text, "html.parser").get_text()[:1000]
                    st.write(txt)
                except Exception:
                    st.write("Couldn't fetch contents (site blocked or slow).")
        except Exception as e:
            st.error(f"Search failed: {e}")

def py_download_website_ui():
    st.write("Download single-page HTML + images (simple).")
    url = st.text_input("Website URL", "https://example.com")
    if st.button("Download"):
        if requests is None:
            st.error("requests not installed.")
            return
        try:
            r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=15)
            os.makedirs("downloaded_site", exist_ok=True)
            html_path = os.path.join("downloaded_site", "index.html")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(r.text)
            soup = BeautifulSoup(r.text, "html.parser")
            images = []
            for img in soup.find_all("img"):
                src = img.get("src")
                if not src:
                    continue
                src = requests.compat.urljoin(url, src)
                try:
                    rr = requests.get(src, timeout=10, headers={"User-Agent":"Mozilla/5.0"})
                    name = os.path.basename(src.split("?")[0]) or f"img_{len(images)}.jpg"
                    with open(os.path.join("downloaded_site", name), "wb") as imf:
                        imf.write(rr.content)
                    images.append(name)
                except Exception:
                    pass
            st.success(f"Saved HTML to {html_path}. Images: {images}")
        except Exception as e:
            st.error(f"Download failed: {e}")

def py_create_image_ui():
    st.write("Create a simple digital image (PIL)")
    text = st.text_input("Text", "Hello from Python")
    w = st.number_input("Width", value=800)
    h = st.number_input("Height", value=400)
    if st.button("Generate Image"):
        if Image is None:
            st.error("Pillow not installed. `pip install pillow`")
            return
        try:
            img = Image.new("RGB", (w, h), color=(30, 30, 30))
            d = ImageDraw.Draw(img)
            try:
                fnt = ImageFont.truetype("DejaVuSans.ttf", 40)
            except Exception:
                fnt = ImageFont.load_default()
            d.text((20, 20), text, font=fnt, fill=(200, 200, 255))
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            buf.seek(0)
            st.image(buf)
            st.download_button("Download PNG", data=buf, file_name="image.png", mime="image/png")
        except Exception as e:
            st.error(str(e))

def py_swap_faces_ui():
    st.write("Swap faces in two images (requires heavy deps: face_recognition + dlib + opencv).")
    img1 = st.file_uploader("Image 1", type=["png","jpg","jpeg"])
    img2 = st.file_uploader("Image 2", type=["png","jpg","jpeg"])
    if st.button("Swap Faces"):
        if face_recognition is None:
            st.error("face_recognition/dlib/opencv not installed — face swap unavailable.")
            return
        if not img1 or not img2:
            st.error("Upload two images.")
            return
        try:
            im1_bytes = img1.read()
            im2_bytes = img2.read()
            a = face_recognition.load_image_file(io.BytesIO(im1_bytes))
            b = face_recognition.load_image_file(io.BytesIO(im2_bytes))
            l1 = face_recognition.face_landmarks(a)
            l2 = face_recognition.face_landmarks(b)
            if not l1 or not l2:
                st.error("Couldn't detect faces in one of the images.")
                return
            # simplified swap using seamlessClone – crude but demo
            import cv2, numpy as np
            src = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
            dst = cv2.cvtColor(b, cv2.COLOR_RGB2BGR)
            def bbox(land):
                xs, ys = [], []
                for k in land.values():
                    for p in k:
                        xs.append(p[0]); ys.append(p[1])
                return min(xs), min(ys), max(xs), max(ys)
            x1,y1,x2,y2 = bbox(l1[0])
            x3,y3,x4,y4 = bbox(l2[0])
            mask = np.zeros(src.shape[:2], src.dtype)
            mask[y1:y2, x1:x2] = 255
            center = ((x3+x4)//2, (y3+y4)//2)
            out = cv2.seamlessClone(src, dst, mask, center, cv2.NORMAL_CLONE)
            _, outbuf = cv2.imencode('.png', out)
            bio = io.BytesIO(outbuf.tobytes())
            st.image(bio)
            st.download_button("Download face_swap.png", data=bio, file_name="face_swap.png", mime="image/png")
        except Exception as e:
            st.error(f"Face swap failed: {e}")

# -------------- Linux tasks --------------

def linux_run_cmd_ui():
    st.write("Run a shell command on the host (be careful).")
    cmd = st.text_input("Command", "ls -la")
    if st.button("Run command"):
        res = safe_run_cmd(cmd, timeout=30)
        if "error" in res:
            st.error(res["error"])
        else:
            if res.get("stdout"):
                st.code(res["stdout"])
            elif res.get("stderr"):
                st.code(res["stderr"])
            else:
                st.write("Return code:", res.get("returncode"))

def linux_demo_comm_ui():
    st.markdown("Demo commands for terminal-based email, WhatsApp, tweet and SMS (you must install and configure CLI tools):")
    st.markdown("- `mail` / `mailx` / `sendmail` for sending email from terminal (install mailutils).")
    st.markdown("- Use `twurl` or `t` gem for Twitter/X CLI posting (requires developer credentials).")
    st.markdown("- For WhatsApp you can script pywhatkit or Whatsapp Web automation tools.")
    st.caption("This pane gives instructions; CLI commands depend on your distro and local configuration.")

def linux_find_gui_cmds_ui():
    st.write("To find the underlying command of a GUI app:")
    st.markdown("1. Check `.desktop` files in `/usr/share/applications` or `~/.local/share/applications` and inspect the `Exec=` line.")
    st.markdown("2. Use `ps aux | grep <app>` while app is running to see the executable path.")
    st.code("grep -R \"Exec=\" /usr/share/applications | grep -i calculator")

def linux_icon_instructions_ui():
    st.markdown("Change icon/logo (GNOME example):")
    st.markdown("1. Find `.desktop` file in `/usr/share/applications` or `~/.local/share/applications`.")
    st.markdown("2. Edit `Icon=` to point to your icon path (png/svg).")
    st.markdown("3. Run `gtk-update-icon-cache` or log out/in.")

def linux_ctrl_signals_ui():
    st.markdown("- **Ctrl+C**: Sends SIGINT to foreground process (interrupt). Equivalent `kill -SIGINT <pid>`.")
    st.markdown("- **Ctrl+Z**: Sends SIGTSTP (stop). Use `fg` to continue or `kill -SIGCONT <pid>`.")

# -------------- Docker tasks --------------

def docker_run_apache_ui():
    st.write("Run Apache (httpd) container and map container port 80 to host port.")
    port = st.number_input("Host port", value=8080, min_value=1, max_value=65535)
    if st.button("Run Apache container"):
        cmd = f"docker run --rm -d -p {port}:80 --name streamlit_apache httpd:2.4"
        res = safe_run_cmd(cmd, timeout=60)
        if res.get("error"):
            st.error(res["error"])
        else:
            if res.get("stderr"):
                st.error(res["stderr"])
            else:
                st.success(f"Apache container started. Visit http://localhost:{port}")

def docker_run_nginx_ui():
    if st.button("Run nginx (localhost:8081)"):
        cmd = "docker run --rm -d -p 8081:80 --name demo_nginx nginx:stable"
        res = safe_run_cmd(cmd, timeout=30)
        if res.get("error"):
            st.error(res["error"])
        else:
            st.success("nginx started at http://localhost:8081")

def docker_build_run_flask_ui():
    st.markdown("Build & run a Flask app Docker image from a directory with a Dockerfile.")
    d = st.text_input("Path to Dockerfile directory", ".")
    if st.button("Build & Run"):
        build_cmd = f"docker build -t my_flask_app {d}"
        run_cmd = "docker run --rm -d -p 5001:5000 --name my_flask_app_instance my_flask_app"
        st.info("Building image (this may take time)...")
        b = safe_run_cmd(build_cmd, timeout=300)
        if b.get("error"):
            st.error(b["error"])
            return
        st.code(b.get("stdout") or b.get("stderr") or "Build returned.")
        r = safe_run_cmd(run_cmd, timeout=30)
        if r.get("error"):
            st.error(r["error"])
            return
        st.success("Flask container started on http://localhost:5001")

def docker_instructions_ui():
    st.markdown("Running systemctl inside Docker is tricky — common approaches:")
    st.markdown("- Use images designed for systemd (privileged) or use a process supervisor like supervisord.")
    st.markdown("- For GUI apps: forward X11 or use VNC. For audio: map PulseAudio socket or ALSA devices.")
    st.code("docker run -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix ...")

# -------------- AWS tasks --------------

def aws_launch_ec2_ui():
    st.write("Launch EC2 instance (Boto3). Use IAM credentials configured or set AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY.")
    if boto3 is None:
        st.error("boto3 not installed. `pip install boto3`")
        return
    image = st.text_input("AMI ID", value=os.getenv("AWS_AMI_ID", "ami-0abcdef"))
    itype = st.text_input("Instance Type", value="t2.micro")
    key = st.text_input("Key pair (optional)")
    if st.button("Launch EC2"):
        try:
            ec2 = boto3.client("ec2")
            params = dict(ImageId=image, InstanceType=itype, MinCount=1, MaxCount=1)
            if key:
                params["KeyName"] = key
            resp = ec2.run_instances(**params)
            st.json(resp)
            st.success("EC2 launch response shown above. Check AWS console for instance status.")
        except ClientError as e:
            st.error(f"AWS error: {e}")
        except Exception as e:
            st.error(f"Failed: {e}")

def aws_terminate_ec2_ui():
    st.write("Terminate EC2 instance")
    if boto3 is None:
        st.error("boto3 not installed.")
        return
    iid = st.text_input("Instance ID")
    if st.button("Terminate"):
        if not iid:
            st.error("Provide instance ID")
            return
        try:
            ec2 = boto3.client("ec2")
            resp = ec2.terminate_instances(InstanceIds=[iid])
            st.json(resp)
            st.success("Terminate request sent.")
        except ClientError as e:
            st.error(f"AWS error: {e}")
        except Exception as e:
            st.error(f"Failed: {e}")

def aws_presign_s3_ui():
    st.write("Generate presigned S3 URL to allow upload without AWS login.")
    if boto3 is None:
        st.error("boto3 not installed.")
        return
    bucket = st.text_input("Bucket name")
    key = st.text_input("Object key (e.g. uploads/file.txt)")
    if st.button("Generate presigned put URL"):
        if not bucket or not key:
            st.error("Provide bucket and key")
            return
        try:
            s3 = boto3.client("s3")
            url = s3.generate_presigned_url('put_object', Params={'Bucket': bucket, 'Key': key}, ExpiresIn=3600)
            st.code(url)
            st.success("Use PUT with that URL to upload file (valid 1 hour).")
        except ClientError as e:
            st.error(f"AWS error: {e}")
        except Exception as e:
            st.error(f"Failed: {e}")

def aws_transcribe_ui():
    st.write("Start AWS Transcribe job for audio in S3 (S3 -> Transcribe).")
    if boto3 is None:
        st.error("boto3 not installed.")
        return
    bucket = st.text_input("Bucket name")
    key = st.text_input("S3 key to audio file")
    job = st.text_input("Transcription job name")
    if st.button("Start Transcribe job"):
        if not bucket or not key or not job:
            st.error("Please fill bucket, key and job name.")
            return
        try:
            trans = boto3.client("transcribe")
            uri = f"s3://{bucket}/{key}"
            resp = trans.start_transcription_job(
                TranscriptionJobName=job,
                Media={'MediaFileUri': uri},
                MediaFormat=key.split(".")[-1],
                LanguageCode='en-US'
            )
            st.json(resp)
            st.success("Transcription job started. Use AWS Console or `get_transcription_job` to check status.")
        except ClientError as e:
            st.error(f"AWS error: {e}")
        except Exception as e:
            st.error(f"Failed: {e}")

# -------------- UI routing --------------

if section == "Python":
    st.header("Python Tasks")
    py_task = st.selectbox("Choose Python task", [
        "Read RAM",
        "Send WhatsApp (web)",
        "Send WhatsApp (Twilio)",
        "Send Email (SMTP)",
        "Send SMS (Twilio)",
        "Make Phone Call (Twilio)",
        "Google Search & Fetch",
        "Download Website (single page)",
        "Create a digital image",
        "Swap faces in two images"
    ])
    if py_task == "Read RAM":
        py_read_ram()
    elif py_task == "Send WhatsApp (web)":
        py_whatsapp_web_ui()
    elif py_task == "Send WhatsApp (Twilio)":
        py_whatsapp_twilio_ui()
    elif py_task == "Send Email (SMTP)":
        py_send_email_smtp_ui()
    elif py_task == "Send SMS (Twilio)":
        py_send_sms_twilio_ui()
    elif py_task == "Make Phone Call (Twilio)":
        py_make_call_twilio_ui()
    elif py_task == "Google Search & Fetch":
        py_google_search_ui()
    elif py_task == "Download Website (single page)":
        py_download_website_ui()
    elif py_task == "Create a digital image":
        py_create_image_ui()
    elif py_task == "Swap faces in two images":
        py_swap_faces_ui()

elif section == "Linux":
    st.header("Linux Tasks")
    linux_task = st.selectbox("Choose Linux task", [
        "Run a shell command and view output",
        "Send email/WhatsApp/tweet via terminal (instructions)",
        "Find terminal commands behind GUI apps",
        "Change icon/logo instructions",
        "Add terminals / GUI instructions",
        "Explain Ctrl+C and Ctrl+Z signals"
    ])
    if linux_task == "Run a shell command and view output":
        linux_run_cmd_ui()
    elif linux_task == "Send email/WhatsApp/tweet via terminal (instructions)":
        linux_demo_comm_ui()
    elif linux_task == "Find terminal commands behind GUI apps":
        linux_find_gui_cmds_ui()
    elif linux_task == "Change icon/logo instructions":
        linux_icon_instructions_ui()
    elif linux_task == "Add terminals / GUI instructions":
        st.markdown("Install terminals, e.g., `sudo apt install tilix kitty` or `sudo apt install alacritty`.")
    elif linux_task == "Explain Ctrl+C and Ctrl+Z signals":
        linux_ctrl_signals_ui()

elif section == "Docker":
    st.header("Docker Tasks")
    docker_task = st.selectbox("Choose Docker task", [
        "Run Apache in Docker",
        "Run Flask app in Docker (build & run)",
        "Run nginx container",
        "Run graphical software inside Docker (instructions)",
        "Enable audio for Docker container (instructions)",
        "Docker-in-Docker (DIND) info"
    ])
    if docker_task == "Run Apache in Docker":
        docker_run_apache_ui()
    elif docker_task == "Run Flask app in Docker (build & run)":
        docker_build_run_flask_ui()
    elif docker_task == "Run nginx container":
        docker_run_nginx_ui()
    elif docker_task == "Run graphical software inside Docker (instructions)":
        docker_instructions_ui()
    elif docker_task == "Enable audio for Docker container (instructions)":
        st.markdown("Map PulseAudio/ALSA sockets and pass devices; example in docs.")
    elif docker_task == "Docker-in-Docker (DIND) info":
        st.markdown("Use `docker:dind` with `--privileged` or use remote docker host.")

elif section == "AWS":
    st.header("AWS Tasks")
    aws_task = st.selectbox("Choose AWS task", [
        "Launch EC2 (Boto3)",
        "Terminate EC2 (Boto3)",
        "Presigned S3 upload URL",
        "Start Transcribe job (S3 -> Transcribe)",
        "Get CloudWatch logs (simple)",
        "Notes: S3 Storage classes / AMI GUI notes"
    ])
    if aws_task == "Launch EC2 (Boto3)":
        aws_launch_ec2_ui()
    elif aws_task == "Terminate EC2 (Boto3)":
        aws_terminate_ec2_ui()
    elif aws_task == "Presigned S3 upload URL":
        aws_presign_s3_ui()
    elif aws_task == "Start Transcribe job (S3 -> Transcribe)":
        aws_transcribe_ui()
    elif aws_task == "Get CloudWatch logs (simple)":
        st.write("Simple CloudWatch logs fetch (needs boto3):")
        if boto3 is None:
            st.error("boto3 not installed.")
        else:
            lg = st.text_input("Log group name")
            if st.button("Fetch logs"):
                try:
                    logs = boto3.client("logs")
                    resp = logs.filter_log_events(logGroupName=lg, limit=20)
                    st.json(resp)
                except Exception as e:
                    st.error(f"CloudWatch error: {e}")
    elif aws_task == "Notes: S3 Storage classes / AMI GUI notes":
        st.markdown("- S3 classes: STANDARD, INTELLIGENT_TIERING, STANDARD_IA, ONEZONE_IA, GLACIER.")
        st.markdown("- For AMI with GUI: search AWS Marketplace for Desktop images; use VNC/remote desktop to connect.")

# Footer notes
st.sidebar.markdown("---")
st.sidebar.markdown("⚠️ The app executes real actions (shell, AWS, Twilio, Docker). Use with caution.")
