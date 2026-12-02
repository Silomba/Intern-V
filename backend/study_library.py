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
    return '<section id="studyLibrary" data-user="'+E(uid)+'">'+"""<div class="study-intro"><div><p>Read your notes, focus and practise at your own pace.</p></div><a class="btn" href="/workplace">Back to workspace</a></div>
<nav class="study-tabs" aria-label="Library sections">
<button type="button" data-study-tab="documents" aria-controls="studyDocumentsPanel" aria-pressed="true">Documents</button>
<button type="button" data-study-tab="study" aria-controls="studyReadingPanel" aria-pressed="false">Study</button>
<button type="button" data-study-tab="practice" aria-controls="studyPracticePanel" aria-pressed="false">Practice</button>
<button type="button" data-study-tab="history" aria-controls="studyHistoryPanel" aria-pressed="false">History</button>
</nav><div id="studyNotice" role="status"></div>
<section class="card study-timer" id="studyTimerPanel" hidden aria-label="Study timer">
<div class="study-timer-top"><div><h2>Study timer</h2><div id="studyStatus">Ready to study</div></div><div class="study-clock" id="studyClock" aria-label="Remaining focus time">25:00</div></div>
<div class="study-timer-controls"><div><label for="studyMinutes">Focus goal (minutes)</label><input class="field" type="number" id="studyMinutes" min="1" max="180" value="25"></div><div class="actions"><button type="button" class="btn primary" id="studyStart">Start study</button><button type="button" class="btn" id="studyPause" disabled>Pause</button><button type="button" class="btn" id="studyEnd" disabled>End</button></div></div>
<div class="study-stats"><div>Focused<strong id="studyFocused">00:00</strong></div><div>Time away<strong id="studyAway">00:00</strong></div><div>Interruptions<strong id="studyCount">0</strong></div></div>
<details class="study-details"><summary>About focus tracking and interruptions</summary><p class="muted">Reading and Practice count as study time. Documents, History or leaving the page interrupt the timer. Manual breaks are separate. Browser visibility is an estimate, not proof of attention or monitoring of other apps.</p><div id="studyInterrupts"></div></details>
</section>
<section class="card study-shelf" id="studyDocumentsPanel" data-study-panel="documents"><div class="study-panel-head"><div><h2>Your documents</h2><p class="muted">Choose a document to start studying.</p></div><span id="studyDocCount" class="study-count">0 / 15</span></div><div class="study-import"><label for="studyUpload">Upload notes</label><input id="studyUpload" type="file" accept=".txt,.md,.pdf,.docx"><p class="muted">PDF, DOCX, TXT or MD · Maximum 6 MB (6 MiB)</p><details><summary>Paste notes instead</summary><label for="studyTitle">Title</label><input id="studyTitle" class="field" maxlength="100"><label for="studyPaste">Notes</label><textarea id="studyPaste" rows="5" maxlength="120000"></textarea><button type="button" class="btn" id="studyAdd">Save notes</button></details></div><div id="studyDocs"></div>
<details class="study-details"><summary>Storage, privacy and data controls</summary><p class="muted">Text files and pasted notes stay on this device. PDF and DOCX files are sent to Intern-V for temporary text extraction, not AI. Scans and original formatting are not supported. Saved per account in this browser, not encrypted from other users of this device. Sign-out does not erase the library. No cross-device sync.</p><p class="muted">Export includes your notes and study history. Keep downloaded files private.</p><div class="actions"><button type="button" class="btn" id="studyExport">Export library</button><button type="button" class="btn danger" id="studyErase">Erase library and history</button></div><p><a href="/privacy">Privacy &amp; data</a></p></details></section>
<section class="card" id="studyReadingPanel" data-study-panel="study" hidden><div class="study-panel-head"><h2 id="studyDocTitle">Reader</h2><button type="button" class="btn" data-study-open="documents">Choose notes</button></div><div class="study-sections"><button type="button" class="btn" id="studyPrev" disabled>Previous</button><span id="studySection">No document</span><button type="button" class="btn" id="studyNext" disabled>Next</button></div><div class="study-reader-controls"><button class="btn" type="button" id="studyFontMinus" aria-label="Decrease reading font">A−</button><span id="studyFontSize">18 px</span><button class="btn" type="button" id="studyFontPlus" aria-label="Increase reading font">A+</button><button class="btn" type="button" id="studyWhole" aria-pressed="true">Read by section</button></div><div id="studyReader" class="reader-size-18" tabindex="0">Select or import study material to begin.</div><div class="actions"><button type="button" class="btn primary" data-study-open="practice" id="studyGoPractice">Practise this document</button></div></section>
<section class="card" id="studyPracticePanel" data-study-panel="practice" hidden><div class="study-panel-head"><div><h2>Study with ELI</h2><p id="studyPracticeSource" class="muted">Choose a document first.</p></div><button type="button" class="btn" data-study-open="study">Read notes</button></div><p id="studyAIStatus" class="muted">Checking AI availability…</p><button class="btn" type="button" id="studyRetryAI">Check AI connection</button><p class="muted" id="studyCoverage"></p><label class="option study-consent"><input type="checkbox" id="studyConsent"> Allow ELI to process this document for quizzes and exams (or the current section for explanations).</label><details class="study-details"><summary>AI privacy</summary><p class="muted">Avoid private or confidential notes. The AI provider may process or retain excerpts under its own policies; Intern-V does not persist new library AI responses.</p></details><div class="study-practice-actions"><button type="button" class="btn" id="studyExplain" disabled>Explain section</button><button type="button" class="btn primary" id="studyQuiz" disabled>Quick quiz</button></div><div class="study-exam-settings"><h3>Written examination</h3><p class="muted">Answer a balanced set of six questions, from basic concepts to practical problem-solving. Reveal the marking guide when finished.</p><button type="button" class="btn primary" id="studyExam" disabled>Generate examination</button></div><div id="studyOutput" aria-live="polite"></div></section>
<section class="card" id="studyHistoryPanel" data-study-panel="history" hidden><h2>Study history</h2><p class="muted">Review focused time, breaks and interruptions from completed sessions.</p><div class="study-history-summary"><div><span>Sessions</span><strong id="studyHistoryCount">0</strong></div><div><span>Focused time</span><strong id="studyHistoryFocus">00:00</strong></div><div><span>Time away</span><strong id="studyHistoryAway">00:00</strong></div></div><div id="studyHistory"></div></section></section>"""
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
    kind=sys.argv[1];parts=[];truncated=False;missing_pages=0
    if kind=='pdf':
        from pypdf import PdfReader
        if not raw.startswith(b'%PDF-'):sys.exit(1)
        pdf=PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted:sys.exit(1)
        truncated=len(pdf.pages)>80
        for page in pdf.pages[:80]:
            content=page.extract_text() or ''
            if not content.strip():missing_pages+=1
            parts.append(content)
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
    print(json.dumps({'text':text[:120000],'truncated':truncated or len(text)>120000 or missing_pages>0},ensure_ascii=True))
