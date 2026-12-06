"""StockWise — antarmuka Streamlit final sesuai revisi diskusi terakhir."""
import html
import streamlit as st
from assistant import answer, SUGGESTIONS
from engine import EXAMPLE_DATA, WHY, THRESHOLDS, analyze, display_status, stock_scenario

st.set_page_config(page_title='StockWise | Analisis Persediaan', page_icon='📦', layout='wide')
st.markdown('''
<style>
.block-container{max-width:1180px;padding-top:1.8rem;padding-bottom:2.8rem}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#103531 0%,#184841 100%);border-right:1px solid #d7e4df}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] span{color:#eff7f3}
[data-testid="stSidebar"] [data-baseweb="select"]{background:#f8fbfa;border-radius:10px}
[data-testid="stMetric"]{background:#ffffff;border:1px solid #e4ece9;border-radius:18px;padding:16px 18px;box-shadow:0 10px 30px rgba(17,52,47,.04)}
[data-testid="stMetricValue"]{font-size:1.8rem}
.stButton>button{border-radius:12px;padding:.7rem 1rem;font-weight:600}
.hero{background:linear-gradient(135deg,#113a34 0%,#1d5c52 100%);color:#fff;border-radius:24px;padding:32px 30px 28px;box-shadow:0 16px 40px rgba(17,58,52,.18);margin-bottom:22px}
.hero .tag{font-size:.72rem;letter-spacing:.18em;text-transform:uppercase;font-weight:700;color:#cde9e0}
.hero h1{font-size:2.25rem;line-height:1.05;margin:.35rem 0 .6rem;color:#fff;letter-spacing:-.03em}
.hero p{font-size:1rem;max-width:720px;color:#e4f2ed;margin:0}
.quick-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:18px 0 8px}
.quick-card{background:#fff;border:1px solid #e6eeeb;border-radius:20px;padding:18px 18px 14px;box-shadow:0 12px 30px rgba(17,52,47,.04)}
.quick-card .icon{font-size:1.5rem;line-height:1}
.quick-card h3{font-size:1.08rem;margin:.55rem 0 .3rem;color:#103531}
.quick-card p{font-size:.92rem;line-height:1.55;color:#45615b;margin:0}
.section-card{background:#fff;border:1px solid #e6eeeb;border-radius:20px;padding:18px 18px 14px;box-shadow:0 12px 30px rgba(17,52,47,.04);margin-bottom:18px}
.section-card h3{margin:.2rem 0 .9rem;color:#133a34}
.status-box{padding:18px 20px;border-radius:18px;border:1px solid;border-left:8px solid;margin:8px 0 18px}
.status-box h3{margin:0;font-size:1.4rem}
.status-box p{margin:.35rem 0 0}
.info-chip-wrap{display:flex;gap:10px;flex-wrap:wrap;margin:.65rem 0 0}
.info-chip{padding:.55rem .8rem;border-radius:999px;background:#eef6f3;border:1px solid #d9e8e2;color:#245247;font-size:.87rem}
.soft-title{font-size:.96rem;font-weight:700;color:#254841;margin:.2rem 0 .55rem}
.bar-wrap{margin:0 0 14px}.bar-title{font-size:.92rem;font-weight:700;margin-bottom:6px;color:#21453f}.bar-label{font-size:.85rem;color:#5a736d}.track{height:12px;background:#e5ece9;border-radius:999px;overflow:hidden;margin:5px 0 10px}.fill{height:100%;border-radius:999px}
.finding-card{background:#fbfcfc;border:1px solid #e7efec;border-radius:16px;padding:14px 14px 12px;height:100%}
.finding-card h4{margin:0 0 .25rem;font-size:1rem;color:#133a34}.finding-card .value{font-weight:700;margin-bottom:.35rem}.finding-card p{margin:0;font-size:.88rem;color:#58706a;line-height:1.5}
.action-box{background:#f8fbfa;border:1px solid #e2ece8;border-radius:16px;padding:14px 15px;margin-bottom:10px}
.action-box strong{display:block;color:#123a34;margin-bottom:4px}
.muted{font-size:.85rem;color:#6b817c}
.small-space{height:6px}
@media (max-width: 900px){.quick-grid{grid-template-columns:1fr}.hero h1{font-size:1.8rem}}
</style>
''', unsafe_allow_html=True)


def fmt(x):
    return f'{x:,.2f}'.rstrip('0').rstrip('.').replace(',', 'X').replace('.', ',').replace('X', '.')


def hero(title, description):
    st.markdown(
        f'<div class="hero"><div class="tag">StockWise / Inventory Insight</div><h1>{html.escape(title)}</h1><p>{html.escape(description)}</p></div>',
        unsafe_allow_html=True,
    )


def quick_cards(items):
    html_cards = ''.join(
        f'<div class="quick-card"><div class="icon">{icon}</div><h3>{html.escape(title)}</h3><p>{html.escape(desc)}</p></div>'
        for icon, title, desc in items
    )
    st.markdown(f'<div class="quick-grid">{html_cards}</div>', unsafe_allow_html=True)


def section_start(title):
    st.markdown(f'<div class="section-card"><h3>{html.escape(title)}</h3>', unsafe_allow_html=True)


def section_end():
    st.markdown('</div>', unsafe_allow_html=True)


def status_view(result):
    colors = {
        'KRITIS': ('#8d2431', '#fff1f3'),
        'MENDESAK': ('#8b5a08', '#fff8e8'),
        'PERLU PENGADAAN': ('#8b5a08', '#fff8e8'),
        'TERKENDALI': ('#19694b', '#ebfaf2'),
    }
    messages = {
        'KRITIS': 'Stok berisiko tidak cukup sampai pasokan berikutnya datang.',
        'MENDESAK': 'Stok perlu diperhatikan karena pengadaan ulang dan lead time sama-sama sensitif.',
        'PERLU PENGADAAN': 'Stok sudah melewati batas pemesanan ulang ke arah bawah.',
        'TERKENDALI': 'Belum ada sinyal pengadaan mendesak menurut aturan model saat ini.',
    }
    fg, bg = colors[result['status']]
    st.markdown(
        f'<div class="status-box" style="background:{bg};border-color:{fg};color:{fg}"><h3>{display_status(result)}</h3><p>{messages[result["status"]]}</p></div>',
        unsafe_allow_html=True,
    )


def metric_view(result):
    d, m = result['input'], result['metrics']
    cols = st.columns(4)
    cols[0].metric('Stok saat ini', f'{fmt(d["current_stock"])} ton')
    cols[1].metric('Reorder point', f'{fmt(d["reorder_point"])} ton')
    cols[2].metric('Cakupan stok', f'{fmt(m["coverage_days"])} hari')
    cols[3].metric('Lead time', f'{fmt(d["lead_time_days"])} hari')


def bars_view(result):
    d = result['input']
    coverage = d['current_stock'] / d['daily_demand']
    lead = d['lead_time_days']

    def draw_bar(title, a, al, b, bl, unit, warning):
        scale = max(a, b, 1e-9)
        color_main = '#cb4756' if warning else '#25926a'
        return f'''<div class="bar-wrap">
        <div class="bar-title">{html.escape(title)}</div>
        <div class="bar-label">{html.escape(al)} · {fmt(a)} {html.escape(unit)}</div>
        <div class="track"><div class="fill" style="width:{100*a/scale:.4f}%;background:{color_main}"></div></div>
        <div class="bar-label">{html.escape(bl)} · {fmt(b)} {html.escape(unit)}</div>
        <div class="track"><div class="fill" style="width:{100*b/scale:.4f}%;background:#8ca19c"></div></div>
        </div>'''

    left, right = st.columns(2)
    with left:
        st.markdown(draw_bar('Posisi persediaan', d['current_stock'], 'Stok aktual', d['reorder_point'], 'Reorder point', 'ton', d['current_stock'] < d['reorder_point']), unsafe_allow_html=True)
    with right:
        st.markdown(draw_bar('Ketahanan stok', coverage, 'Cakupan stok', lead, 'Lead time', 'hari', coverage < lead), unsafe_allow_html=True)


def findings_view(result):
    d, facts = result['input'], result['initial_facts']
    coverage = d['current_stock'] / d['daily_demand']
    gap = max(0, d['lead_time_days'] - coverage)
    items = [
        ('📦', 'Posisi stok', 'Di bawah batas' if facts['stock_below_rop'] else 'Masih aman', f'Stok {fmt(d["current_stock"])} ton dibanding reorder point {fmt(d["reorder_point"])} ton.'),
        ('⏳', 'Risiko kekurangan bahan', 'Berisiko' if facts['coverage_below_lead_time'] else 'Tidak terpicu', f'Cakupan {fmt(coverage)} hari dan lead time {fmt(d["lead_time_days"])} hari.' + (f' Ada selisih sekitar {fmt(gap)} hari.' if gap else '')),
        ('📈', 'Perubahan permintaan', 'Meningkat' if facts['demand_increasing'] else 'Stabil menurut model', f'Perubahan permintaan {fmt(d["demand_change_pct"])}%.'),
        ('🏭', 'Kapasitas gudang', 'Hampir penuh' if facts['warehouse_nearly_full'] else 'Masih cukup', f'Utilisasi {fmt(d["warehouse_utilization_pct"])}%; ambang model {THRESHOLDS["warehouse_nearly_full_pct"]}%.'),
        ('🚚', 'Pemasok utama', 'Tersedia' if d['main_supplier_available'] else 'Tidak tersedia', 'Sumber pasokan utama untuk kondisi saat ini.'),
        ('🔄', 'Pemasok alternatif', 'Tersedia' if d['backup_supplier_available'] else 'Tidak tersedia', 'Cadangan pasokan bila pemasok utama terkendala.'),
    ]
    cols = st.columns(3)
    for i, (icon, title, value, desc) in enumerate(items):
        cols[i % 3].markdown(
            f'<div class="finding-card"><h4>{icon} {html.escape(title)}</h4><div class="value">{html.escape(value)}</div><p>{html.escape(desc)}</p></div>',
            unsafe_allow_html=True,
        )


def conclusion_view(result):
    d = result['input']
    coverage = d['current_stock'] / d['daily_demand']
    lead = d['lead_time_days']
    gap = max(0, lead - coverage)
    memory = result['memory']
    if memory.get('stockout_risk'):
        text = f'Stok saat ini hanya cukup sekitar {fmt(coverage)} hari, sedangkan pasokan baru diperkirakan datang dalam {fmt(lead)} hari. Itu sebabnya sistem membaca adanya potensi kekurangan bahan sekitar {fmt(gap)} hari.'
    elif memory.get('urgent_procurement'):
        text = f'Stok sudah perlu diperhatikan karena berada di bawah batas pemesanan ulang, sementara lead time {fmt(lead)} hari tergolong panjang dalam model ini.'
    elif memory.get('reorder_required'):
        text = 'Stok sudah turun melewati reorder point, sehingga sistem menyarankan evaluasi pengadaan ulang meskipun belum terindikasi kritis.'
    else:
        text = 'Untuk data saat ini, belum ada aturan yang memicu pengadaan mendesak. Namun stok tetap perlu dipantau secara berkala.'
    st.write(text)

    if result['recommendations']:
        st.markdown('<div class="small-space"></div>', unsafe_allow_html=True)
        st.markdown('**Langkah yang bisa diperhatikan**')
        groups = [
            ('Persediaan', ['stockout_risk', 'urgent_procurement', 'reorder_required', 'large_order_review']),
            ('Gudang & koordinasi', ['storage_review', 'manager_approval']),
            ('Pemasok', ['use_backup_supplier', 'supplier_escalation', 'confirm_main_supplier']),
        ]
        bykey = {x['key']: x for x in result['recommendations']}
        for group, keys in groups:
            selected = [bykey[k] for k in keys if k in bykey]
            if selected:
                details = ' '.join(x['detail'] for x in selected)
                st.markdown(f'<div class="action-box"><strong>{html.escape(group)}</strong>{html.escape(details)}</div>', unsafe_allow_html=True)

    scenario = stock_scenario(result)
    if scenario:
        st.markdown('**Gambaran kalau stok dinaikkan**')
        st.write(
            f'Jika stok secara hipotetis menjadi **{fmt(scenario["input"]["current_stock"])} ton**, dengan input lain tetap, '
            f'cakupan berubah menjadi **{fmt(scenario["metrics"]["coverage_days"])} hari** dan statusnya menjadi **{display_status(scenario)}**.'
        )
        st.caption('Ini hanya gambaran kecukupan stok, bukan rekomendasi jumlah pembelian.')


def beranda_page():
    hero('Cek kondisi stok bahan baku dengan lebih cepat', 'StockWise membantu membaca kondisi persediaan berdasarkan stok, kebutuhan harian, lead time, kapasitas gudang, dan kondisi pemasok.')
    quick_cards([
        ('📥', 'Masukkan data', 'Isi data stok, kebutuhan harian, gudang, dan pemasok sesuai kondisi yang ingin dicek.'),
        ('🧠', 'Analisis otomatis', 'Sistem membaca kondisi stok dengan aturan forward chaining di belakang layar.'),
        ('✅', 'Lihat hasilnya', 'Status stok, alasan singkat, dan langkah yang perlu diperhatikan langsung ditampilkan.'),
    ])
    if 'result' in st.session_state:
        st.markdown('### Hasil terakhir')
        status_view(st.session_state['result'])
        metric_view(st.session_state['result'])
        st.markdown('<div class="info-chip-wrap"><div class="info-chip">Bahan baku: Polypropylene (PP)</div><div class="info-chip">Mode: evaluasi persediaan</div><div class="info-chip">Sesi ini memiliki hasil analisis aktif</div></div>', unsafe_allow_html=True)
    else:
        section_start('Siap mulai?')
        st.write('Belum ada analisis pada sesi ini. Kalau ingin melihat hasil, langsung buka halaman **Analisis Persediaan** lalu isi data yang ingin dicek.')
        section_end()
    st.button('Mulai analisis', type='primary', use_container_width=True, on_click=lambda: st.session_state.update(nav='Analisis Persediaan'))
    st.caption('Catatan: hasil pada aplikasi ini merupakan pendukung keputusan berbasis aturan, bukan data stok real-time.')


def analisis_page():
    hero('Analisis persediaan', 'Isi data yang ingin dicek, lalu lihat apakah stok berada dalam kondisi aman, perlu perhatian, atau kritis.')
    st.caption('Gunakan nilai contoh sebagai awal, lalu sesuaikan dengan kondisi Anda.')
    data = st.session_state.get('last_input', EXAMPLE_DATA)
    section_start('Masukkan data persediaan')
    with st.form('inventory_form'):
        left, right = st.columns(2)
        with left:
            st.markdown('**Persediaan & kebutuhan**')
            stock = st.number_input('Stok saat ini (ton)', min_value=0.0, value=float(data['current_stock']), step=5.0, help=WHY['current_stock'])
            rop = st.number_input('Reorder point (ton)', min_value=0.0, value=float(data['reorder_point']), step=5.0, help=WHY['reorder_point'])
            daily = st.number_input('Kebutuhan harian (ton/hari)', min_value=0.1, value=float(data['daily_demand']), step=0.5, help=WHY['daily_demand'])
            trend = st.number_input('Perubahan permintaan (%)', min_value=-100.0, max_value=500.0, value=float(data['demand_change_pct']), step=5.0, help=WHY['demand_change_pct'])
        with right:
            st.markdown('**Gudang & pemasok**')
            lead = st.number_input('Lead time pemasok (hari)', min_value=0, value=int(data['lead_time_days']), step=1, help=WHY['lead_time_days'])
            warehouse = st.number_input('Utilisasi gudang (%)', min_value=0, max_value=100, value=int(data['warehouse_utilization_pct']), step=1, help=WHY['warehouse_utilization_pct'])
            options = ['Tersedia', 'Tidak tersedia']
            main = st.selectbox('Pemasok utama', options, index=0 if data['main_supplier_available'] else 1, help=WHY['main_supplier_available'])
            backup = st.selectbox('Pemasok alternatif', options, index=0 if data['backup_supplier_available'] else 1, help=WHY['backup_supplier_available'])
        submitted = st.form_submit_button('Analisis Sekarang', type='primary', use_container_width=True)
    section_end()

    if submitted:
        values = dict(
            current_stock=stock,
            reorder_point=rop,
            daily_demand=daily,
            demand_change_pct=trend,
            lead_time_days=lead,
            warehouse_utilization_pct=warehouse,
            main_supplier_available=(main == 'Tersedia'),
            backup_supplier_available=(backup == 'Tersedia'),
        )
        try:
            st.session_state['result'] = analyze(values)
            st.session_state['last_input'] = values
            st.session_state['chat_history'] = []
        except ValueError as exc:
            st.session_state.pop('result', None)
            st.session_state['chat_history'] = []
            st.error(str(exc))

    if 'result' in st.session_state:
        result = st.session_state['result']
        st.markdown('### Hasil evaluasi')
        status_view(result)
        metric_view(result)
        bars_view(result)
        st.markdown('### Kenapa hasilnya seperti ini?')
        findings_view(result)
        st.markdown('### Kesimpulan singkat')
        conclusion_view(result)
        st.button('Tanya hasil ini ke StockWise Assistant', use_container_width=True, on_click=lambda: st.session_state.update(nav='Tanya StockWise'))
    else:
        st.info('Isi datanya lalu klik **Analisis Sekarang** untuk melihat hasil evaluasi stok.')


def assistant_page():
    hero('Tanya StockWise', 'Kalau ada hasil yang ingin dipahami lebih lanjut, tanyakan langsung di sini dengan bahasa sehari-hari.')
    result = st.session_state.get('result')
    if result:
        st.markdown('<div class="info-chip-wrap"><div class="info-chip">Konteks: hasil analisis terakhir aktif</div><div class="info-chip">Bahan baku: Polypropylene (PP)</div></div>', unsafe_allow_html=True)
        status_view(result)
    else:
        st.info('Belum ada hasil analisis aktif. Anda tetap bisa bertanya soal fungsi input atau cara kerja umum sistem.')
        st.button('Ke Analisis Persediaan', on_click=lambda: st.session_state.update(nav='Analisis Persediaan'))

    st.caption('Asisten ini berbasis aturan dan membaca hasil analisis terakhir. Bukan chatbot generatif umum.')
    history = st.session_state.setdefault('chat_history', [])

    with st.chat_message('assistant'):
        st.markdown('Halo! Saya siap membantu menjelaskan hasil analisis StockWise. Anda bisa memilih pertanyaan cepat atau mengetik pertanyaan sendiri.')

    st.markdown('**Pertanyaan cepat**')
    cols = st.columns(2)
    chosen = None
    for i, q in enumerate(SUGGESTIONS):
        if cols[i % 2].button(q, key=f'suggest_{i}', use_container_width=True):
            chosen = q

    if st.button('Hapus percakapan', use_container_width=True):
        history.clear()

    for item in history:
        with st.chat_message(item['role']):
            st.markdown(item['content'])

    prompt = st.chat_input('Contoh: Kenapa stok saya kritis?')
    question = prompt or chosen
    if question and question.strip():
        question = question.strip()
        reply = answer(question, result)
        history.extend([{'role': 'user', 'content': question}, {'role': 'assistant', 'content': reply}])
        with st.chat_message('user'):
            st.markdown(question)
        with st.chat_message('assistant'):
            st.markdown(reply)


with st.sidebar:
    st.title('📦 StockWise')
    st.caption('Raw Material Inventory')
    page = st.selectbox('Pilih menu', ['Beranda', 'Analisis Persediaan', 'Tanya StockWise'], key='nav')
    st.divider()
    st.caption('Fokus demo: analisis persediaan')
    st.caption('Bahan baku contoh: Polypropylene (PP)')

{'Beranda': beranda_page, 'Analisis Persediaan': analisis_page, 'Tanya StockWise': assistant_page}[page]()
