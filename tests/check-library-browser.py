"""Real browser on local HTTP with a synthetic account and mocked AI status."""
import pathlib, sys, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from backend import study_library
import html
class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/my-library':
            body=('<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/study-library.css">'+study_library.page(999,lambda s:html.escape(str(s)))+'<script src="/study-clock.js"></script><script src="/study-library.js"></script>').encode()
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        else:super().do_GET()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root/'web')))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        b=p.chromium.launch()
        page=b.new_page(viewport={'width':390,'height':844})
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.route('**/api/ai/status',lambda r:r.fulfill(json={'enabled':True,'provider':'groq','providerName':'Groq','csrf':'fixture'}))
        page.route('**/api/ai/ask',lambda r:r.fulfill(json={'questions':[{'question':'What is a queue?','options':['FIFO','LIFO','Tree','Graph'],'correct':0,'explanation':'FIFO order.','evidence':'A queue follows FIFO ordering.'}]}))
        page.goto(f'http://127.0.0.1:{server.server_port}/my-library')
        assert page.locator('[data-study-tab]').all_text_contents()==['Documents','Study','Practice','History']
        assert page.locator('#studyDocumentsPanel').is_visible() and not page.locator('#studyTimerPanel').is_visible()
        page.get_by_text('Paste notes instead').click()
        page.locator('#studyTitle').fill('Sample notes')
        source='A queue follows FIFO ordering. A stack follows LIFO ordering. '+('Additional study notes about testing. '*120)+'END OF DOCUMENT: check the final topic.'
        page.locator('#studyPaste').fill(source)
        page.locator('#studyAdd').click()
        page.get_by_role('button',name='Sample notes').click()
        assert page.locator('#studyReadingPanel').is_visible() and page.locator('#studyTimerPanel').is_visible()
        assert 'END OF DOCUMENT' in page.locator('#studyReader').inner_text()
        page.locator('#studyFontPlus').click()
        assert page.locator('#studyReader').evaluate('(el)=>getComputedStyle(el).fontSize')=='20px'
        page.locator('#studyWhole').click()
        assert 'END OF DOCUMENT' not in page.locator('#studyReader').inner_text()
        page.locator('#studyWhole').click()
        page.locator('#studyStart').click()
        page.locator('[data-study-tab=documents]').click()
        assert page.locator('#studyTimerPanel').is_visible()
        assert page.locator('#studyStatus').inner_text()=='Interrupted'
        page.wait_for_timeout(1100)
        page.locator('[data-study-tab=study]').click()
        assert page.locator('#studyCount').inner_text()=='1'
        page.locator('#studyGoPractice').click()
        assert page.locator('#studyPracticePanel').is_visible()
        assert page.locator('#studyStatus').inner_text()=='Studying'
        assert 'Sample notes' in page.locator('#studyPracticeSource').inner_text()
        page.locator('#studyConsent').check()
        page.locator('#studyQuiz').click()
        page.get_by_role('button',name='FIFO',exact=True).click()
        assert '1 correct' in page.locator('#studyOutput').inner_text()
        assert page.locator('#studyBloom').count()==0
        assert 'taxonomy' not in page.locator('#studyPracticePanel').inner_text().lower()
        page.unroute('**/api/ai/ask')
        def exam(route):
            req=route.request.post_data_json
            assert req['mode']=='study_exam' and req['context']=={'document':source}
            route.fulfill(json={'questions':[{'question':q,'marks':2,'modelAnswer':'A sample answer.','rubric':[{'criterion':'Relevant answer','marks':2}],'evidence':'A queue follows FIFO ordering.'} for q in ['Define a queue.','Explain FIFO.','Apply FIFO.','Analyze ordering.','Evaluate a queue.','Design a queue.']]})
        page.route('**/api/ai/ask',exam)
        page.locator('#studyExam').click()
        page.get_by_role('heading',name='Examination practice · 12 marks').wait_for()
        assert page.locator('#studyOutput textarea').count()==6
        assert page.locator('#studyOutput').get_by_text('2 marks',exact=True).count()==6
        assert not page.get_by_text('Suggested answer',exact=True).first.is_visible()
        assert 'taxonomy' not in page.locator('#studyOutput').inner_text().lower()
        page.locator('#studyEnd').click()
        page.locator('[data-study-tab=history]').click()
        assert page.locator('#studyHistoryCount').inner_text()=='1'
        assert 'Sample notes' in page.locator('#studyHistory').inner_text()
        page.reload()
        assert page.locator('#studyDocumentsPanel').is_visible()
        assert page.get_by_role('button',name='Sample notes').is_visible()
        assert not errors,errors
        b.close()
finally:server.shutdown()
print('PASS: mobile library tabs, note selection, timer interruptions, practice, history and persistence')
