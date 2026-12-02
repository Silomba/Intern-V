"""Study imports are transient, bounded and never stored on the server."""
import base64, binascii, json, pathlib, subprocess, sys, threading
class ImportErrorSafe(ValueError):pass
MAX_FILE=6*1024*1024
MAX_REQUEST=4*((MAX_FILE+2)//3)+1024
REQUEST_SLOTS=threading.BoundedSemaphore(1)
SLOTS=threading.BoundedSemaphore(1)
def extract(data):
    if not isinstance(data,dict) or data.get('kind') not in ('pdf','docx') or not isinstance(data.get('data'),str):raise ImportErrorSafe('Choose a PDF or DOCX file.')
    if len(data['data'])>4*((MAX_FILE+2)//3):raise ImportErrorSafe('Maximum file size is 6 MB (6 MiB).')
    try:raw=base64.b64decode(data['data'],validate=True)
    except (ValueError,binascii.Error):raise ImportErrorSafe('Invalid file encoding.') from None
    if not 0<len(raw)<=MAX_FILE:raise ImportErrorSafe('Maximum file size is 6 MB (6 MiB).')
    if not SLOTS.acquire(False):raise ImportErrorSafe('Document reader is busy. Try again.')
    try:
        run=subprocess.run([sys.executable,str(pathlib.Path(__file__).resolve()),data['kind']],input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=12,check=False)
        if run.returncode!=0:raise ImportErrorSafe('Cannot extract this document. Use a text-based PDF, DOCX or paste notes.')
        result=json.loads(run.stdout)
        if not isinstance(result,dict) or not isinstance(result.get('text'),str) or len(result['text'])>120000:raise ImportErrorSafe('Invalid document output.')
        if not result['text'].strip():raise ImportErrorSafe('No readable text found. Scanned PDFs need OCR before import.')
        return result
    except subprocess.TimeoutExpired:raise ImportErrorSafe('Document extraction timed out. Try a smaller file.') from None
    finally:SLOTS.release()
def page(uid,E):
    return '<section id="studyLibrary" data-user="'+E(uid)+'"><div class="study-intro"><div><h2>Your personal study space</h2><p>Import modules or notes, focus on a reading session and ask ELI for help.</p></div><a class="btn" href="/workplace">Back to workspace</a></div><div id="studyNotice" role="status"></div><div class="study-layout"><article class="card study-shelf"><h2>Documents</h2><label for="studyUpload">Import file (TXT, MD, PDF, DOCX)</label><input id="studyUpload" type="file" accept=".txt,.md,.pdf,.docx"><p class="muted">Text files stay on this device. PDF/DOCX (up to 6 MB (6 MiB)) are sent to Intern-V for temporary text extraction, not AI. Scans and original formatting are not supported.</p><details><summary>Paste notes instead</summary><label for="studyTitle">Title</label><input id="studyTitle" class="field" maxlength="100"><label for="studyPaste">Notes</label><textarea id="studyPaste" rows="5" maxlength="120000"></textarea><button type="button" class="btn" id="studyAdd">Save notes</button></details><div id="studyDocs"></div><div class="actions"><button class="btn" id="studyExport">Export library</button><button class="btn danger" id="studyErase">Erase library and history</button></div><p class="muted">Export includes your notes and time history. Keep the downloaded file private. <a href="/privacy">Privacy &amp; data</a></p><p class="muted">Saved per account in this browser, not encrypted from other users of this device. Sign-out alone does not erase it. No cross-device sync.</p></article><div class="study-main"><article class="card"><h2>Study mode</h2><label for="studyMinutes">Focused study goal (minutes)</label><input class="field" type="number" id="studyMinutes" min="1" max="180" value="25"><div class="study-clock" id="studyClock" aria-label="Remaining focus time">25:00</div><div id="studyStatus" role="status">Ready to study</div><div class="actions"><button class="btn primary" id="studyStart">Start study</button><button class="btn" id="studyPause" disabled>Pause</button><button class="btn" id="studyEnd" disabled>End session</button></div><div class="study-stats"><div>Focused<strong id="studyFocused">00:00</strong></div><div>Interrupted<strong id="studyAway">00:00</strong></div><div>Interruptions<strong id="studyCount">0</strong></div></div><p class="muted">Hidden page or leaving this screen pauses focused time. Browser visibility estimates, not proof of attention or monitoring of other apps.</p><div id="studyInterrupts"></div></article><article class="card"><h2 id="studyDocTitle">Reader</h2><div class="study-sections"><button class="btn" id="studyPrev" disabled>Previous</button><span id="studySection">No document</span><button class="btn" id="studyNext" disabled>Next</button></div><pre id="studyReader" tabindex="0">Select or import study material to begin.</pre></article><article class="card"><h2>Study with ELI</h2><p id="studyAIStatus" class="muted">Checking AI availability…</p><label class="option"><input type="checkbox" id="studyConsent"> I agree to send only the selected section to the current AI provider. Avoid private or confidential notes. The AI provider may process or retain excerpts under its own policies; Intern-V does not persist new library AI responses.</label><div class="actions"><button class="btn primary" id="studyExplain" disabled>Explain section</button><button class="btn" id="studyQuiz" disabled>Quick quiz</button></div><label for="studyBloom">Examination level (Bloom’s taxonomy)</label><select class="field" id="studyBloom"><option value="mixed">Mixed levels</option><option value="remember">Remember — define, list</option><option value="understand">Understand — explain, describe</option><option value="apply">Apply — demonstrate, use</option><option value="analyze">Analyze — differentiate, examine</option><option value="evaluate">Evaluate — justify, critique</option><option value="create">Create — design, develop</option></select><p class="muted">Exam questions use written answers, marks and a self-assessment rubric. AI feedback is not a formal grade.</p><button class="btn primary" id="studyExam" disabled>Generate examination</button><div id="studyOutput" aria-live="polite"></div></article><article class="card"><h2>Study history</h2><div id="studyHistory"></div></article></div></div></section>'
if __name__=='__main__':
    # Isolated process: CPU, address space and wall-clock limits for untrusted document parsing.
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
        resource.setrlimit(resource.RLIMIT_CPU,(6,6))
        resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    except ImportError:pass
    import io, zipfile, xml.etree.ElementTree as ET
    raw=sys.stdin.buffer.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:sys.exit(1)
    kind=sys.argv[1];parts=[];truncated=False
    if kind=='pdf':
        from pypdf import PdfReader
        if not raw.startswith(b'%PDF-'):sys.exit(1)
        pdf=PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted:sys.exit(1)
        truncated=len(pdf.pages)>80
        for page in pdf.pages[:80]:
            parts.append(page.extract_text() or '')
            if sum(map(len,parts))>120000:truncated=True;break
    elif kind=='docx':
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            info=z.getinfo('word/document.xml')
            if info.file_size>4*1024*1024:sys.exit(1)
            xml=z.read(info)
            if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper():sys.exit(1)
            root=ET.fromstring(xml)
            ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
            for p in root.iter(ns+'p'):
                parts.append(''.join(t.text or '' for t in p.iter(ns+'t')))
                if sum(map(len,parts))>120000:truncated=True;break
    else:sys.exit(1)
    text='\n\n'.join(parts).replace('\x00','')
    print(json.dumps({'text':text[:120000],'truncated':truncated or len(text)>120000},ensure_ascii=True))
