"""Hybrid routing: local expert system and optional general-purpose OpenAI API."""
import json
import re
import threading
import time
from collections import deque
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from assistant import answer, normalize

MODES = ('Otomatis', 'Persediaan', 'Umum')
GENERAL_SUGGESTIONS = ('Jelaskan apa itu teknik industri.', 'Apa itu machine learning?', 'Beri tips belajar yang efektif.', 'Bagaimana membuat presentasi menarik?')
STOCK_TERMS = re.compile(r'\b(stok|persediaan|stockout|reorder point|rop|lead time|pemasok|supplier|gudang|kebutuhan harian|permintaan harian|perubahan permintaan|utilisasi gudang|forward chaining|stockwise|eoq|r0[1-9]|r10)\b')
STOCK_FOLLOWUP = re.compile(r'^(apa (tindak lanjut|yang harus dilakukan)|bagaimana (agar|status|pemasok|gudang)|berapa hari|kenapa (kritis|aman)|mengapa (kritis|aman)|aturan apa yang aktif)\b')
SOCIAL = {'halo','hai','hi','hello','selamat pagi','selamat siang','selamat sore','selamat malam','terima kasih','makasih'}
UNKNOWN = 'Saya belum mengenali pertanyaan itu.'
NO_ANALYSIS = 'Belum ada hasil analisis.'
# In-memory guard shared across sessions in this server process, not a billing guarantee.
_lock = threading.Lock()
_calls = deque()

def route(question, mode='Otomatis', history=()):
    if mode == 'Persediaan': return 'stock'
    if mode == 'Umum': return 'general'
    q = normalize(question)
    if q in SOCIAL or not q: return 'stock'
    if STOCK_TERMS.search(q): return 'stock'
    if STOCK_FOLLOWUP.search(q) and (not history or history[-1].get('source') == 'stock'): return 'stock'
    return 'general'

def reserve_call(now=None):
    now = time.monotonic() if now is None else now
    with _lock:
        while _calls and now-_calls[0] >= 86400: _calls.popleft()
        if len(_calls) >= 40 or sum(now-t < 60 for t in _calls) >= 4: return False
        _calls.append(now)
        return True

def general_context(history):
    # Do not forward expert-system answers or inventory snapshots automatically.
    return [{'role':x['role'],'content':str(x['content'])[:2500]} for x in history if x.get('source')=='general' and x.get('ok',True) and x.get('role') in ('user','assistant')][-6:]

def general_answer(question, history=(), api_key='', model='gpt-4.1-mini'):
    if not api_key:
        return 'Mode tanya jawab umum belum diaktifkan oleh pengelola StockWise. Pertanyaan persediaan tetap dapat dijawab tanpa API. Pilih mode Persediaan untuk melanjutkan.', False
    if not reserve_call():
        return 'Batas penggunaan AI umum pada server telah tercapai. Coba lagi nanti atau gunakan mode Persediaan yang tetap tersedia.', False
    data = {'model': model, 'instructions': ('Anda adalah asisten umum StockWise. Jawab dalam bahasa pengguna secara natural, jelas dan akurat. '
        'Jangan mengaku telah melihat stok, hasil inferensi, sistem internal, atau data terbaru. '
        'Anda tidak memiliki akses ke hasil analisis persediaan. Untuk keputusan stok aktual, arahkan ke mode Persediaan. '
        'Jangan mengarang fakta atau sumber; akui ketidakpastian. Tidak ada akses pencarian internet langsung. '
        'Jangan meminta kata sandi atau kredensial.'),
        'input': general_context(history)+[{'role':'user','content':question[:1500]}],
        'max_output_tokens': 700, 'store': False}
    req = Request('https://api.openai.com/v1/responses', data=json.dumps(data).encode('utf-8'), headers={'Authorization':'Bearer '+api_key,'Content-Type':'application/json'}, method='POST')
    try:
        with urlopen(req,timeout=35) as response:
            obj=json.load(response)
        parts=[]
        for item in obj.get('output',[]):
            if item.get('type')=='message':
                for c in item.get('content',[]):
                    if c.get('type')=='output_text' and c.get('text'): parts.append(c['text'])
                    elif c.get('type')=='refusal' and c.get('refusal'): parts.append(c['refusal'])
        if not parts: return 'AI umum belum menghasilkan jawaban. Silakan coba pertanyaan lain.', False
        text='\n\n'.join(parts)
        if obj.get('status')=='incomplete': text+='\n\n*Jawaban terpotong oleh batas panjang keluaran.*'
        return text, True
    except HTTPError as exc:
        if exc.code in (401,403): return 'Koneksi AI umum belum terotorisasi. Pengelola perlu memeriksa konfigurasi API.', False
        if exc.code==429: return 'Layanan AI sedang dibatasi atau kuota API telah habis. Silakan coba lagi nanti.', False
        return 'Layanan AI umum sedang mengalami kendala. Mode Persediaan tetap dapat digunakan.', False
    except (URLError,TimeoutError,ValueError,OSError):
        return 'Koneksi ke AI umum belum berhasil. Silakan coba lagi nanti. Mode Persediaan tetap dapat digunakan.', False

def respond(question, result=None, mode='Otomatis', history=(), api_key='', model='gpt-4.1-mini'):
    source=route(question,mode,history)
    if source=='stock':
        text=answer(question,result)
        # Explicit separation: unrecognized inventory question does not silently go outside the app.
        if text.startswith(UNKNOWN): text+=' Untuk pertanyaan umum, pilih mode Umum.'
        return {'content':text,'source':'stock','ok':True}
    text,ok=general_answer(question,history,api_key,model)
    return {'content':text,'source':'general','ok':ok}
