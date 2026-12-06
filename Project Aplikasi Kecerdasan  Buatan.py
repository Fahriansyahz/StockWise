"""StockWise — antarmuka Streamlit revisi asistensi."""
import streamlit as st
import html
from assistant import answer, SUGGESTIONS
from engine import EXAMPLE_DATA, WHY, THRESHOLDS, analyze, display_status, stock_scenario

st.set_page_config(page_title='StockWise | Analisis Persediaan',page_icon='📦',layout='wide')
st.markdown('''<style>
.block-container{max-width:1160px;padding-top:2.3rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#132d2a;color:#fff}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{color:#e9f3ef}
[data-testid="stSidebar"] [data-baseweb="select"]{color:#142b29}
.sw-hero{background:#153a34;color:#fff;padding:26px 30px;border-radius:14px;margin:0 0 22px}
.sw-hero h1{color:#fff;font-size:2rem;margin:5px 0;padding:0;letter-spacing:-.035em}
.sw-hero p{color:#d6e7df;font-size:.95rem;margin:7px 0 0}
.sw-kicker{font-size:.72rem;letter-spacing:.15em;font-weight:700;color:#b6ded0}
.sw-status{padding:19px 23px;border:1px solid;border-left:6px solid;border-radius:10px;margin:12px 0 18px}
.sw-status h3{margin:0;padding:0;font-size:1.4rem;color:inherit}
.sw-status p{margin:5px 0 0;color:inherit}
[data-testid="stMetric"]{padding:14px 16px;border:1px solid #d8e3df;border-radius:9px}
[data-testid="stMetricValue"]{font-size:1.65rem}
.sw-bars{font-size:.86rem;margin:14px 0 20px}.sw-track{height:12px;border-radius:4px;background:#e3e9e6;overflow:hidden;margin:4px 0 12px}.sw-fill{height:100%;border-radius:4px}
.sw-table{width:100%;border-collapse:collapse;font-size:.9rem}.sw-table th{text-align:left;font-size:.78rem;letter-spacing:.02em}.sw-table td,.sw-table th{padding:12px 9px;border-bottom:1px solid #dce4e0;vertical-align:top}
.sw-note{font-size:.84rem;opacity:.78}
</style>''',unsafe_allow_html=True)

def hero(title,description):
    st.markdown(f'<div class="sw-hero"><div class="sw-kicker">STOCKWISE / INVENTORY INTELLIGENCE</div><h1>{html.escape(title)}</h1><p>{html.escape(description)}</p></div>',unsafe_allow_html=True)

def n(x):
    return f'{x:,.2f}'.rstrip('0').rstrip('.').replace(',','X').replace('.',',').replace('X','.')

def status(result):
    label=display_status(result)
    colors={'KRITIS':('#a12632','#fff1f1'),'MENDESAK':('#92580b','#fff6e5'),'PERLU PENGADAAN':('#92580b','#fff6e5'),'TERKENDALI':('#176246','#eaf7f0')}
    fg,bg=colors[result['status']]
    messages={'KRITIS':'Cakupan stok lebih pendek daripada waktu tunggu pasokan.','MENDESAK':'Pengadaan ulang perlu diprioritaskan karena waktu tunggu panjang.','PERLU PENGADAAN':'Stok berada di bawah batas pemesanan ulang.','TERKENDALI':'Aturan saat ini tidak memicu tindakan pengadaan.'}
    st.markdown(f'<div class="sw-status" style="color:{fg};background:{bg};border-color:{fg}"><h3>{label}</h3><p>{messages[result["status"]]}</p></div>',unsafe_allow_html=True)

def metrics(result):
    d,m=result['input'],result['metrics']
    a,b,c,e=st.columns(4)
    a.metric('Stok aktual',f'{n(d["current_stock"])} ton')
    b.metric('Batas pemesanan',f'{n(d["reorder_point"])} ton')
    c.metric('Cakupan stok',f'{n(m["coverage_days"])} hari')
    e.metric('Waktu tunggu',f'{n(m["lead_time_days"])} hari')

def bars(result):
    d=result['input']; coverage=d['current_stock']/d['daily_demand']; lead=d['lead_time_days']
    def pair(title,a,al,b,bl,unit,flag):
        scale=max(a,b,1e-9); color='#ba3942' if flag else '#238568'
        st.markdown(f'<div class="sw-bars"><strong>{title}</strong><br>{al} · {n(a)} {unit}<div class="sw-track"><div class="sw-fill" style="width:{100*a/scale:.4f}%;background:{color}"></div></div>{bl} · {n(b)} {unit}<div class="sw-track"><div class="sw-fill" style="width:{100*b/scale:.4f}%;background:#82948d"></div></div></div>',unsafe_allow_html=True)
    left,right=st.columns(2)
    with left: pair('Posisi persediaan',d['current_stock'],'Stok aktual',d['reorder_point'],'Reorder point','ton',d['current_stock']<d['reorder_point'])
    with right: pair('Ketahanan persediaan',coverage,'Cakupan stok',lead,'Waktu tunggu','hari',coverage<lead)

def findings(result):
    d,f,m=result['input'],result['initial_facts'],result['metrics']; rows=[]
    rows.append(('Posisi stok','Di bawah batas' if f['stock_below_rop'] else 'Mencapai / di atas batas',f'{n(d["current_stock"])} ton dibanding {n(d["reorder_point"])} ton.'))
    coverage=d['current_stock']/d['daily_demand']; gap=max(0,d['lead_time_days']-coverage)
    rows.append(('Risiko kehabisan','Berisiko' if f['coverage_below_lead_time'] else 'Tidak terpicu',f'Cakupan {n(coverage)} hari; waktu tunggu {n(d["lead_time_days"])} hari.'+(f' Selisih sekitar {n(gap)} hari.' if gap else '')))
    rows.append(('Perubahan permintaan','Meningkat' if f['demand_increasing'] else 'Tidak meningkat',f'Perubahan {n(d["demand_change_pct"])}%.'))
    rows.append(('Kapasitas gudang','Hampir penuh' if f['warehouse_nearly_full'] else 'Tidak melewati batas model',f'Utilisasi {n(d["warehouse_utilization_pct"])}%; ambang model {THRESHOLDS["warehouse_nearly_full_pct"]}%.'))
    rows.append(('Kondisi pemasok','Utama tersedia' if d['main_supplier_available'] else 'Utama tidak tersedia','Alternatif tersedia.' if d['backup_supplier_available'] else 'Alternatif tidak tersedia.'))
    return rows

def table(headers,rows):
    head=''.join(f'<th>{html.escape(str(x))}</th>' for x in headers)
    body=''.join('<tr>'+''.join(f'<td>{html.escape(str(x))}</td>' for x in r)+'</tr>' for r in rows)
    st.markdown(f'<table class="sw-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>',unsafe_allow_html=True)

def result_view(result):
    st.subheader('Hasil evaluasi persediaan'); status(result); metrics(result); bars(result)
    st.subheader('Faktor penentu kondisi stok')
    table(['Faktor','Temuan','Dasar penilaian'],findings(result))
    st.subheader('Kesimpulan dan tindak lanjut')
    memory=result['memory']
    if memory.get('stockout_risk'):
        st.write('Prioritas evaluasi adalah mencegah kekurangan bahan sebelum pasokan datang. Selisih waktu merupakan indikator risiko dengan asumsi kebutuhan harian konstan, bukan kepastian tanggal kehabisan.')
    elif memory.get('urgent_procurement'):
        st.write('Stok belum terindikasi habis sebelum pasokan datang, tetapi kebutuhan pengadaan ulang dan waktu tunggu panjang memerlukan perhatian.')
    elif memory.get('reorder_required'):
        st.write('Stok melewati batas pemesanan ulang ke arah bawah, sehingga perlu evaluasi pengadaan.')
    else:
        st.write('Tidak ada tindakan pengadaan yang dipicu oleh aturan saat ini. Tetap pantau perubahan persediaan dan ketersediaan pasokan.')
    if result['recommendations']:
        # Kelompokkan temuan, tanpa menjalankan transaksi atau menentukan kuantitas pesanan.
        groups=[('Persediaan',['stockout_risk','urgent_procurement','reorder_required','large_order_review']),('Gudang & koordinasi',['storage_review','manager_approval']),('Pasokan',['use_backup_supplier','supplier_escalation','confirm_main_supplier'])]
        bykey={x['key']:x for x in result['recommendations']}
        rows=[]
        for group,keys in groups:
            selected=[bykey[k] for k in keys if k in bykey]
            if selected: rows.append((group,' '.join(x['detail'] for x in selected)))
        table(['Area perhatian','Tindak lanjut evaluasi'],rows)
    scenario=stock_scenario(result)
    if scenario:
        st.subheader('Gambaran kecukupan persediaan')
        target=scenario['input']['current_stock']; current=result['input']['current_stock']
        st.write(f'Jika stok secara hipotetis sebesar {n(target)} ton (dibanding stok aktual {n(current)} ton), dengan input lain tetap, cakupan menjadi {n(scenario["metrics"]["coverage_days"])} hari dan status menjadi **{display_status(scenario)}**.')
        st.caption('Skenario dihitung ulang oleh mesin inferensi dengan stok = maksimum dari reorder point dan kebutuhan selama lead time. Ini bukan jumlah pesanan yang disarankan; kapasitas fisik dan ketersediaan pemasok tidak berubah serta belum diuji kelayakannya.')
    st.caption('Prototipe pendukung keputusan; ambang dan aturan masih perlu validasi sumber pakar/literatur.')

def analysis_page():
    hero('Analisis persediaan','Evaluasi kondisi bahan baku Polypropylene (PP) berdasarkan data stok, kebutuhan, gudang dan pemasok.')
    st.caption('Nilai awal adalah data contoh. Ubah sesuai kondisi yang ingin dievaluasi.')
    d=st.session_state.get('last_input',EXAMPLE_DATA)
    with st.form('inventory'):
        l,r=st.columns(2)
        with l:
            st.markdown('**Persediaan & kebutuhan**')
            stock=st.number_input('Stok saat ini (ton)',min_value=0.0,value=float(d['current_stock']),step=5.0,help=WHY['current_stock'])
            rop=st.number_input('Reorder point (ton)',min_value=0.0,value=float(d['reorder_point']),step=5.0,help=WHY['reorder_point'])
            daily=st.number_input('Kebutuhan harian (ton/hari)',min_value=0.1,value=float(d['daily_demand']),step=.5,help=WHY['daily_demand'])
            trend=st.number_input('Perubahan permintaan (%)',min_value=-100.0,max_value=500.0,value=float(d['demand_change_pct']),step=5.0,help=WHY['demand_change_pct'])
        with r:
            st.markdown('**Gudang & pemasok**')
            lead=st.number_input('Lead time pemasok (hari)',min_value=0,value=int(d['lead_time_days']),step=1,help=WHY['lead_time_days'])
            warehouse=st.number_input('Utilisasi gudang (%)',min_value=0,max_value=100,value=int(d['warehouse_utilization_pct']),step=1,help=WHY['warehouse_utilization_pct'])
            opts=['Tersedia','Tidak tersedia']
            main=st.selectbox('Pemasok utama',opts,index=0 if d['main_supplier_available'] else 1,help=WHY['main_supplier_available'])
            backup=st.selectbox('Pemasok alternatif',opts,index=0 if d['backup_supplier_available'] else 1,help=WHY['backup_supplier_available'])
        submitted=st.form_submit_button('Analisis kondisi stok',type='primary',use_container_width=True)
    if submitted:
        values=dict(current_stock=stock,reorder_point=rop,daily_demand=daily,demand_change_pct=trend,lead_time_days=lead,warehouse_utilization_pct=warehouse,main_supplier_available=main==opts[0],backup_supplier_available=backup==opts[0])
        try:
            st.session_state['result']=analyze(values); st.session_state['last_input']=values
            st.session_state['chat_history']=[]
        except ValueError as exc:
            st.session_state.pop('result',None); st.session_state['chat_history']=[]; st.error(str(exc))
    if 'result' in st.session_state:
        st.divider(); result_view(st.session_state['result'])
        st.button('Tanyakan hasil kepada StockWise Assistant', on_click=lambda: st.session_state.update(nav='StockWise Assistant'), use_container_width=True)
    else:
        st.info('Isi data lalu jalankan analisis untuk melihat status dan faktor penentunya.')

def dashboard():
    hero('Ringkasan persediaan','Sistem pendukung evaluasi stok bahan baku untuk staf gudang dan purchasing.')
    st.markdown('**Polypropylene (PP)** · Pemantauan berdasarkan input pengguna, bukan stok real-time.')
    if 'result' in st.session_state:
        st.subheader('Hasil analisis terakhir'); status(st.session_state['result']); metrics(st.session_state['result']); bars(st.session_state['result'])
    else:
        st.info('Belum ada hasil analisis pada sesi ini.')
    st.button('Buka analisis persediaan',type='primary',on_click=lambda: st.session_state.update(nav='Analisis Persediaan'))
    st.caption('Status: merah = stok kritis; kuning = perlu perhatian; hijau = aman menurut aturan model, bukan jaminan pasokan.')

def assistant_page():
    hero('StockWise Assistant','Tanyakan hasil analisis persediaan dan alasan rekomendasi dalam bahasa sehari-hari.')
    result=st.session_state.get('result')
    if result:
        st.caption('Konteks: analisis terakhir · Polypropylene (PP)')
        status(result)
        metrics(result)
    else:
        st.info('Belum ada analisis. Anda tetap dapat bertanya tentang fungsi input atau cara kerja sistem.')
        st.button('Mulai analisis persediaan', on_click=lambda: st.session_state.update(nav='Analisis Persediaan'))
    st.caption('Asisten berbasis aturan, bukan AI generatif. Jawaban mengikuti hasil analisis terakhir; riwayat direset ketika analisis baru dijalankan.')
    history=st.session_state.setdefault('chat_history',[])
    with st.chat_message('assistant'):
        st.markdown('Halo! Saya StockWise Assistant. Saya siap membantu menjelaskan hasil evaluasi persediaan Anda.')
    st.markdown('**Pertanyaan yang bisa diajukan**')
    cols=st.columns(2)
    chosen=None
    for i,q in enumerate(SUGGESTIONS):
        if cols[i%2].button(q,key=f'chat_suggest_{i}',use_container_width=True):
            chosen=q
    if st.button('Hapus riwayat percakapan',key='clear_chat'):
        history.clear()
    for item in history:
        with st.chat_message(item['role']):
            st.markdown(item['content'])
    prompt=st.chat_input('Ketik pertanyaan tentang persediaan…',max_chars=500)
    question=prompt or chosen
    if question and question.strip():
        question=question.strip()
        reply=answer(question,result)
        history.extend([{'role':'user','content':question},{'role':'assistant','content':reply}])
        with st.chat_message('user'):
            st.markdown(question)
        with st.chat_message('assistant'):
            st.markdown(reply)

def guide():
    hero('Panduan penggunaan','Cara membaca hasil evaluasi StockWise dan batasan model.')
    st.write('Masukkan delapan data persediaan, jalankan analisis, kemudian baca status, faktor penentu, dan tindak lanjut evaluasi. Gunakan data aktual untuk mengganti contoh.')
    st.write('StockWise Assistant dapat dibuka setelah analisis untuk menanyakan alasan status, risiko, dan tindak lanjut. Jawaban berasal dari aturan dan hasil analisis terakhir, bukan dari layanan AI generatif.')
    st.markdown('**Arti status**')
    table(['Status','Makna'],[('Stok kritis','Cakupan stok lebih pendek dari lead time.'),('Perlu perhatian','Pengadaan perlu dievaluasi atau diprioritaskan.'),('Stok aman menurut model','Tidak ada aturan pengadaan yang terpicu.')])
    st.markdown('**Dasar penilaian dan batasan**')
    st.write('Cakupan stok = stok aktual / kebutuhan harian. Ambang prototipe: lead time panjang jika > 14 hari; gudang hampir penuh jika > 85%; permintaan meningkat jika > 0%. Batas reorder menggunakan perbandingan ketat stok < reorder point, sesuai kode awal.')
    st.write('Sistem tidak melakukan pembelian, menghitung kuantitas optimal, menjamin pemasok, atau memperbarui stok secara real-time. Status merupakan hasil model berbasis aturan yang belum divalidasi terhadap pakar.')
    from pathlib import Path
    st.download_button('Unduh panduan aturan (Markdown)',Path(__file__).with_name('PANDUAN.md').read_bytes(),file_name='Panduan_StockWise.md',mime='text/markdown')

with st.sidebar:
    st.title('StockWise')
    st.caption('RAW MATERIAL INVENTORY')
    page=st.selectbox('Navigasi',['Dashboard','Analisis Persediaan','StockWise Assistant','Panduan Penggunaan'],key='nav')
    st.divider(); st.caption('Polypropylene (PP) · Prototipe akademik')
{'Dashboard':dashboard,'Analisis Persediaan':analysis_page,'StockWise Assistant':assistant_page,'Panduan Penggunaan':guide}[page]()
