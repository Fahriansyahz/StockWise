"""StockWise — workspace inventori. Mesin inferensi tetap di engine.py."""
import html
import os
import streamlit as st
from engine import EXAMPLE_DATA, WHY, THRESHOLDS, analyze, display_status, stock_scenario
from assistant import SUGGESTIONS
from general_ai import respond, MODES, GENERAL_SUGGESTIONS

st.set_page_config(page_title='StockWise — Inventory workspace', page_icon='📦', layout='wide', initial_sidebar_state='collapsed')

st.markdown('''<style>
:root{--ink:#192e2a;--muted:#657971;--line:#dde7e0;--accent:#146752;--paper:#f4f7f3;--lime:#d9f48b}
.stApp{background:var(--paper)}
.block-container{max-width:1320px;padding:2.6rem 3rem 2.5rem}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{letter-spacing:-.035em}
.stApp [data-testid="stMarkdownContainer"] p{line-height:1.55}
.stApp [data-testid="stWidgetLabel"] p{font-weight:600;font-size:.86rem}
.stApp [data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:22px;padding:1.35rem}
.stApp [data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px}
.stApp [data-testid="stNumberInput"] input,.stApp [data-baseweb="select"]>div{border-radius:10px}
.stApp button[kind="primary"],.stApp button[data-testid="stBaseButton-primary"],.stApp button[data-testid="stBaseButton-primaryFormSubmit"]{background:#146752;border:1px solid #146752;color:white;font-weight:650;border-radius:12px;min-height:43px}
.stApp button[kind="primary"]:hover,.stApp button[data-testid="stBaseButton-primary"]:hover,.stApp button[data-testid="stBaseButton-primaryFormSubmit"]:hover{background:#0e4c3c;color:#fff;border-color:#0e4c3c}
.stApp button[kind="secondary"],.stApp button[data-testid="stBaseButton-secondary"]{border:1px solid #d7e4db;border-radius:12px;background:#fff;color:#25483e;font-weight:600;min-height:42px}
.stApp button[kind="secondary"]:hover,.stApp button[data-testid="stBaseButton-secondary"]:hover{background:#e7f2e9;border-color:#8eb4a0;color:#173e30}
.sw-logo{display:flex;align-items:center;gap:12px;color:var(--ink)}
.sw-mark{height:42px;width:42px;background:#173d32;border-radius:13px;display:grid;place-items:center;flex:none;color:#d9f48b}
.sw-brand{font-size:22px;line-height:1.1;font-weight:800;letter-spacing:-1px}.sw-brand span{color:#18785e}.sw-sub{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#657971;margin-top:4px}
.sw-topline{height:1px;background:var(--line);margin:9px 0 15px}
.sw-overline{font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.14em;color:#54766a;margin:4px 0 9px}
.sw-heading{color:var(--ink);font-size:clamp(29px,3.8vw,46px);font-weight:780;line-height:1.08;letter-spacing:-.055em;margin:0 0 8px}
.sw-lead{color:#62766c;font-size:15px;max-width:720px;margin:0 0 16px;line-height:1.55}
.sw-hero{position:relative;overflow:hidden;background:#e5efdf;border:1px solid #d6e5d5;border-radius:26px;padding:32px;display:grid;grid-template-columns:1.3fr 1fr;gap:24px;align-items:center;min-height:268px;color:var(--ink)}
.sw-hero h1{font-size:clamp(32px,4vw,56px);font-weight:800;line-height:1.04;letter-spacing:-.065em;margin:16px 0;color:#1b382c;padding:0}
.sw-hero h1 em{font-style:normal;color:#18765d}.sw-hero p{font-size:15px;color:#536d60;margin:0;max-width:490px;line-height:1.6}
.sw-tag{display:inline-flex;align-items:center;gap:7px;background:#fff9;border:1px solid #cdddc8;border-radius:99px;padding:6px 11px;font-size:11px;font-weight:700;color:#365c48}.sw-dot{width:7px;height:7px;background:#428962;border-radius:50%;display:inline-block}
.sw-illustration{background:#173d32;border-radius:22px;padding:20px;min-height:210px;color:#edf7e9;box-shadow:0 14px 32px #244f3620;position:relative;overflow:hidden}
.sw-illustration:after{content:"";position:absolute;width:230px;height:230px;border:1px solid #ffffff1a;border-radius:50%;right:-80px;top:-95px;box-shadow:0 0 0 27px #ffffff08,0 0 0 54px #ffffff08;pointer-events:none}
.sw-illustration small{font-size:10px;color:#bed6c6;letter-spacing:.13em;text-transform:uppercase}.sw-illustration h3{color:#f6f9f1;font-size:23px;margin:8px 0 16px;padding:0}.sw-mini-row{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;align-items:end;margin:12px 0}.sw-mini-item{background:#ffffff0c;border:1px solid #ffffff1b;border-radius:12px;padding:9px 7px;font-size:11px;text-align:center}.sw-mini-item i{display:block;width:9px;height:9px;border-radius:50%;margin:2px auto 7px}.sw-mini-caption{color:#c3d6ca;font-size:11px;line-height:1.5;position:relative;z-index:1}
.sw-grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px;margin:14px 0}.sw-step{background:white;border:1px solid var(--line);border-radius:18px;padding:19px;color:var(--ink)}.sw-step .sw-num{font-size:11px;color:#5f8172;font-weight:750;letter-spacing:.1em}.sw-step h3{font-size:18px;margin:13px 0 5px;padding:0;color:#213d32}.sw-step p{font-size:13px;color:#65796f;margin:0;line-height:1.5}
.sw-section{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin:20px 0 8px;color:var(--ink)}.sw-section strong{font-size:21px;letter-spacing:-.04em}.sw-section span{font-size:12px;color:var(--muted)}
.sw-status{display:grid;grid-template-columns:1fr auto;gap:20px;align-items:center;padding:22px 24px;border-radius:20px;border:1px solid var(--line);background:#fff;margin:0 0 12px;color:var(--ink)}.sw-status .pill{display:inline-flex;align-items:center;gap:7px;padding:6px 10px;border-radius:99px;font-size:12px;font-weight:750}.sw-status h2{font-size:25px;margin:9px 0 4px;color:var(--ink);padding:0}.sw-status p{margin:0;font-size:13px;color:#61736b}.sw-figure{font-size:36px;font-weight:800;line-height:1;letter-spacing:-.06em;text-align:right}.sw-figure-sub{font-size:11px;color:#657971;text-align:right;margin-top:6px}
.sw-metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:11px;margin:12px 0}.sw-metric{background:#fff;border:1px solid var(--line);border-radius:16px;padding:17px;color:var(--ink)}.sw-metric .label{font-size:12px;color:#63776d;font-weight:550}.sw-metric .value{font-size:clamp(19px,2.4vw,29px);font-weight:790;letter-spacing:-.055em;line-height:1.1;margin:12px 0 5px;overflow-wrap:anywhere}.sw-metric .unit{font-size:11px;color:#698077}
.sw-compare{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:12px 0}.sw-panel{background:white;border:1px solid var(--line);border-radius:18px;padding:19px;color:var(--ink)}.sw-panel strong{font-size:15px}.sw-bar-label{display:flex;justify-content:space-between;gap:10px;font-size:12px;color:#5a7064;margin:13px 0 5px}.sw-track{height:10px;background:#edf2ec;border-radius:99px;overflow:hidden}.sw-fill{height:100%;border-radius:99px}.sw-panel small{font-size:11px;color:#63796d;display:block;margin-top:12px}
.sw-findings{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.sw-finding{background:#fff;border:1px solid var(--line);border-radius:14px;padding:13px 15px;color:var(--ink)}.sw-finding .top{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:13px;font-weight:650}.sw-finding p{font-size:12px;color:#65776f;margin:7px 0 0}.sw-token{font-size:10px;border-radius:99px;padding:4px 7px;font-weight:700;white-space:normal;text-align:right}
.sw-explain{background:#eaf2e6;border:1px solid #d7e5d4;border-radius:17px;padding:18px;color:#284b38;font-size:14px;line-height:1.6;margin:10px 0}.sw-action{display:flex;gap:12px;align-items:flex-start;background:white;border:1px solid var(--line);border-radius:14px;padding:13px;margin-bottom:8px;color:var(--ink)}.sw-action .index{display:grid;place-items:center;background:#e6f0e6;color:#275a40;width:27px;height:27px;border-radius:9px;font-size:11px;font-weight:750;flex:none}.sw-action strong{display:block;font-size:14px;margin:0 0 3px}.sw-action p{font-size:12px;color:#61766a;margin:0;line-height:1.5}
.sw-chat-card{background:#1a4237;color:#eaf6e9;padding:20px;border-radius:18px;margin:0 0 12px}.sw-chat-card h3{color:white;font-size:18px;padding:0;margin:8px 0}.sw-chat-card p{font-size:12px;color:#ccdfd1;margin:0;line-height:1.5}.sw-chat-card .sw-tag{background:#ffffff10;color:#e6f3e8;border-color:#ffffff26}.sw-chat-mini{display:flex;justify-content:space-between;gap:10px;border-top:1px solid #ffffff22;margin-top:13px;padding-top:12px;font-size:12px}.sw-chat-mini b{color:#d9f48b}
[data-testid="stChatMessage"]{background:#ffffff;border:1px solid #e0e9e2;border-radius:16px;padding:13px 15px;margin-bottom:8px}[data-testid="stChatInput"]{border-radius:13px}
@media(max-width:850px){.block-container{padding:2.2rem 1rem}.sw-hero{grid-template-columns:1fr;padding:23px}.sw-metrics{grid-template-columns:repeat(2,1fr)}.sw-grid3,.sw-compare,.sw-findings{grid-template-columns:1fr}.sw-status{grid-template-columns:1fr}.sw-figure,.sw-figure-sub{text-align:left}}

.sw-aihero{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:25px 28px;margin:0 0 18px;border:1px solid #d9e6d7;border-radius:24px;background:radial-gradient(ellipse at 92% 10%,#d8efb8 0,transparent 42%),linear-gradient(125deg,#edf5e8,#e5f0e7);color:#192e2a}.sw-aihero h1{font-size:clamp(30px,4vw,48px);line-height:1.05;color:#173d32;letter-spacing:-.055em;margin:6px 0 9px;padding:0}.sw-aihero p{max-width:650px;font-size:14px;color:#506d5c;margin:0}.sw-ai-art{flex:none}.sw-mode-card{background:#fff;border:1px solid var(--line);border-radius:18px;padding:16px 17px 13px;color:var(--ink)}.sw-mode-card strong{font-size:17px}.sw-mode-card p{font-size:12px;color:#657971;margin:6px 0 0}.sw-service{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:10px 12px;border:1px solid var(--line);border-radius:11px;background:white;color:#526e61;font-size:12px;margin:4px 0}.sw-service b{color:#214b38;text-align:right}.sw-chat-meter{height:6px;border-radius:20px;overflow:hidden;background:#ffffff24;margin:12px 0 7px}.sw-chat-meter div{height:100%;border-radius:20px}.sw-chat-head{background:#fff;border:1px solid var(--line);border-radius:18px;display:flex;align-items:center;gap:12px;padding:13px 16px;color:#192e2a}.sw-chat-avatar{display:grid;place-items:center;width:41px;height:41px;border-radius:13px;background:#193e33;color:#d9f48b;font-size:13px;font-weight:800;flex:none}.sw-chat-head strong{display:block;font-size:14px}.sw-chat-head small{display:block;color:#657971;font-size:11px}.sw-chat-online{margin-left:auto;font-size:10px;color:#286749;text-align:right}.sw-topicgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:14px}.sw-topicgrid>div{background:#eff5ed;border:1px solid #dce7db;color:#244b37;border-radius:10px;padding:9px;font-size:11px;font-weight:650}.sw-topicgrid b{color:#698f76;font-size:10px;display:block;margin-bottom:3px}.sw-topicgrid small{display:block;color:#5f786b;font-size:10px;margin-top:3px;font-weight:400}.sw-metric .metric-icon{width:30px;height:30px;background:#eaf3e9;border-radius:9px;display:grid;place-items:center;color:#24644a;margin:0 0 9px}.sw-metric .metric-icon svg{width:17px;height:17px}.sw-hero-art{display:block;width:100%;max-height:110px;margin:2px auto 5px}.sw-hero-art svg{width:100%;height:110px}@media(max-width:600px){.sw-aihero{padding:18px}.sw-ai-art{display:none}.sw-topicgrid{grid-template-columns:1fr}.sw-chat-online{display:none}}
</style>''', unsafe_allow_html=True)


def esc(x): return html.escape(str(x))

def fmt(x): return f'{x:,.2f}'.rstrip('0').rstrip('.').replace(',','X').replace('.',',').replace('X','.')

def html_view(markup): st.markdown(markup, unsafe_allow_html=True)

def goto(page): st.session_state['nav_v5'] = page

def heading(kicker,title,desc):
    html_view(f'<div class="sw-overline">{esc(kicker)}</div><div class="sw-heading">{esc(title)}</div><div class="sw-lead">{esc(desc)}</div>')

def section(title, note=''):
    html_view(f'<div class="sw-section"><strong>{esc(title)}</strong><span>{esc(note)}</span></div>')

def tone(result):
    return {'KRITIS':('#a03643','#fbe9eb','Stok kritis'), 'MENDESAK':('#8a5913','#fff1d4','Perlu perhatian'), 'PERLU PENGADAAN':('#8a5913','#fff1d4','Perlu perhatian'), 'TERKENDALI':('#176b4c','#e6f4e5','Aman menurut model')}[result['status']]

def reason(result):
    d=result['input']; cov=d['current_stock']/d['daily_demand']; lead=d['lead_time_days']; gap=max(0,lead-cov)
    if result['status']=='KRITIS': return f'Stok cukup untuk sekitar {fmt(cov)} hari, sementara lead time {fmt(lead)} hari. Ada potensi selisih {fmt(gap)} hari jika kebutuhan tetap dan tidak ada pasokan tambahan.'
    if result['status']=='MENDESAK': return f'Stok berada di bawah reorder point dan lead time {fmt(lead)} hari melewati ambang model. Pengadaan ulang perlu diprioritaskan.'
    if result['status']=='PERLU PENGADAAN': return 'Stok berada di bawah reorder point. Evaluasi pemesanan ulang diperlukan, walaupun belum terindikasi stockout.'
    return 'Tidak ada sinyal pengadaan ulang yang terpicu oleh aturan saat ini. Tetap pantau kebutuhan dan pasokan.'

def status_view(result):
    fg,bg,label=tone(result); d=result['input']; cov=d['current_stock']/d['daily_demand']; gap=max(0,d['lead_time_days']-cov)
    title='Stok perlu segera ditinjau' if result['status']=='KRITIS' else ('Saatnya evaluasi stok' if result['status']!='TERKENDALI' else 'Persediaan terkendali')
    html_view(f'<div class="sw-status"><div><span class="pill" style="color:{fg};background:{bg}">● {esc(label)}</span><h2>{esc(title)}</h2><p>{esc(reason(result))}</p></div><div><div class="sw-figure" style="color:{fg}">{fmt(gap)} hari</div><div class="sw-figure-sub">Potensi selisih cakupan</div></div></div>')

def metrics(result):
    d,m=result['input'],result['metrics']
    rows=[('Stok aktual',d['current_stock'],'ton'),('Reorder point',d['reorder_point'],'ton · batas pemesanan'),('Cakupan stok',m['coverage_days'],'hari'),('Lead time',d['lead_time_days'],'hari · waktu tunggu')]
    paths=['M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10','M3 6h18 M3 12h18 M3 18h12','M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18 M12 7v5l3 2','M2 6h13v11H2z M15 10h4l3 4v3h-7 M5 20h.01 M18 20h.01']
    html_view('<div class="sw-metrics">'+''.join(f'<div class="sw-metric"><div class="metric-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg></div><div class="label">{esc(k)}</div><div class="value">{fmt(v)}</div><div class="unit">{esc(u)}</div></div>' for (k,v,u),path in zip(rows,paths))+'</div>')

def comparisons(result):
    d=result['input']; cov=d['current_stock']/d['daily_demand']
    def pair(title,a,al,b,bl,u):
        scale=max(a,b,1e-9); fg='#c45b62' if a<b else '#23825f'
        def bar(v,l,c): return f'<div class="sw-bar-label"><span>{esc(l)}</span><b>{fmt(v)} {esc(u)}</b></div><div class="sw-track"><div class="sw-fill" style="width:{100*v/scale:.4f}%;background:{c}"></div></div>'
        return f'<div class="sw-panel"><strong>{esc(title)}</strong>{bar(a,al,fg)}{bar(b,bl,"#9cb1a3")}</div>'
    html_view('<div class="sw-compare">'+pair('Posisi persediaan',d['current_stock'],'Stok aktual',d['reorder_point'],'Reorder point','ton')+pair('Ketahanan persediaan',cov,'Cakupan stok',d['lead_time_days'],'Lead time','hari')+'</div>')

def findings(result):
    d,f=result['input'],result['initial_facts']; cov=d['current_stock']/d['daily_demand']
    rows=[('Posisi stok','Di bawah ROP' if f['stock_below_rop'] else 'Mencapai / di atas ROP',f'{fmt(d["current_stock"])} ton dibanding {fmt(d["reorder_point"])} ton.',f['stock_below_rop']),('Kecukupan stok','Berisiko' if f['coverage_below_lead_time'] else 'Cakupan mencukupi',f'{fmt(cov)} hari dibanding lead time {fmt(d["lead_time_days"])} hari.',f['coverage_below_lead_time']),('Permintaan','Meningkat' if f['demand_increasing'] else 'Tidak meningkat',f'Perubahan {fmt(d["demand_change_pct"])}%.',f['demand_increasing']),('Gudang','Melewati ambang' if f['warehouse_nearly_full'] else 'Tidak melewati ambang',f'Utilisasi {fmt(d["warehouse_utilization_pct"])}% · ambang model {THRESHOLDS["warehouse_nearly_full_pct"]}%.',f['warehouse_nearly_full']),('Pemasok utama','Tersedia' if d['main_supplier_available'] else 'Tidak tersedia','Berdasarkan input terakhir.',not d['main_supplier_available']),('Pemasok alternatif','Tersedia' if d['backup_supplier_available'] else 'Tidak tersedia','Berdasarkan input terakhir.',not d['backup_supplier_available'])]
    cards=[]
    for name,value,desc,warn in rows:
        fg,bg=('#915c17','#fff2d9') if warn else ('#23674e','#e8f3e8')
        cards.append(f'<div class="sw-finding"><div class="top"><span>{esc(name)}</span><span class="sw-token" style="color:{fg};background:{bg}">{esc(value)}</span></div><p>{esc(desc)}</p></div>')
    html_view('<div class="sw-findings">'+''.join(cards)+'</div>')

def actions(result):
    bykey={x['key']:x for x in result['recommendations']}
    order=['stockout_risk','urgent_procurement','reorder_required','large_order_review','storage_review','use_backup_supplier','supplier_escalation','confirm_main_supplier','manager_approval']
    active=[bykey[k] for k in order if k in bykey]
    if not active:
        html_view('<div class="sw-explain">Tidak ada tindak lanjut khusus yang dipicu model. Pantau perubahan stok dan pasokan.</div>'); return
    html_view(''.join(f'<div class="sw-action"><span class="index">{i:02}</span><div><strong>{esc(x["title"])}</strong><p>{esc(x["detail"])}</p></div></div>' for i,x in enumerate(active,1)))
    st.caption('Saran evaluasi untuk pengguna; aplikasi tidak melakukan pembelian atau menghubungi pemasok.')

def home():
    html_view('''<div class="sw-hero"><div><span class="sw-tag"><i class="sw-dot"></i> INVENTORY WORKSPACE</span><h1>Kenali stokmu.<br><em>Antisipasi risikonya.</em></h1><p>Periksa kecukupan bahan baku sebelum mengganggu produksi. Temukan kondisi stok, penyebabnya, dan langkah yang perlu dipertimbangkan dalam satu tempat.</p></div><div class="sw-illustration"><small>Inventory health</small><h3>Satu pandangan.<br>Tiga kondisi stok.</h3><div class="sw-hero-art" aria-hidden="true"><svg viewBox="0 0 260 110" fill="none"><path d="M29 32L130 5l101 27v65H29z" fill="#234e40" stroke="#9cc4a7" stroke-width="1.3"/><path d="M29 32h202M48 97V45h164v52M102 45v52M158 45v52M48 70h164" stroke="#9cc4a7" stroke-width="1.3"/><g fill="#7aaa82" stroke="#c6e5bc"><rect x="55" y="52" width="40" height="15" rx="2"/><rect x="110" y="52" width="40" height="15" rx="2"/><rect x="165" y="52" width="40" height="15" rx="2"/><rect x="55" y="77" width="40" height="15" rx="2"/><rect x="110" y="77" width="40" height="15" rx="2"/></g><circle cx="217" cy="87" r="19" fill="#d9f48b"/><path d="m209 87 6 6 11-12" stroke="#173d32" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg></div><div class="sw-mini-row"><div class="sw-mini-item"><i style="background:#f3a0a5"></i>Kritis</div><div class="sw-mini-item"><i style="background:#f2cf80"></i>Perhatian</div><div class="sw-mini-item"><i style="background:#d9f48b"></i>Aman*</div></div><div class="sw-mini-caption">*Menurut aturan model, bukan jaminan pasokan. Ilustrasi kategori, bukan data aktual.</div></div></div>''')
    left,right=st.columns([1,2.6])
    with left: st.button('Mulai analisis  →',type='primary',use_container_width=True,on_click=goto,args=('Analisis Persediaan',))
    section('Cara kerja dalam 3 langkah','Polypropylene (PP)')
    steps=[('01 / INPUT','Masukkan kondisi','Isi data stok, kebutuhan, gudang, dan pemasok.'),('02 / ANALISIS','Cek kecukupan','Sistem membaca kondisi berdasarkan aturan yang tersedia.'),('03 / INSIGHT','Ambil langkah','Lihat faktor penyebab dan saran evaluasi yang relevan.')]
    html_view('<div class="sw-grid3">'+''.join(f'<div class="sw-step"><div class="sw-num">{esc(a)}</div><h3>{esc(b)}</h3><p>{esc(c)}</p></div>' for a,b,c in steps)+'</div>')
    result=st.session_state.get('result')
    section('Analisis terakhir','Sesi ini')
    if result: status_view(result); metrics(result)
    else: html_view('<div class="sw-panel"><strong>Belum ada hasil analisis</strong><small>Mulai dengan data contoh atau masukkan kondisi persediaanmu sendiri.</small></div>')
    st.caption('StockWise · Pendukung keputusan persediaan · Bukan pemantauan stok real-time.')

def analysis_page():
    heading('Workspace / 01','Analisis persediaan','Cek kondisi bahan baku PP dan lihat potensi risiko sebelum pasokan berikutnya datang.')
    data=st.session_state.get('last_input',EXAMPLE_DATA)
    section('Data persediaan','8 input · nilai awal adalah contoh')
    with st.form('inventory_workspace'):
        l,r=st.columns(2,gap='large')
        with l:
            st.markdown('**01 — Stok & kebutuhan**')
            stock=st.number_input('Stok saat ini (ton)',min_value=0.,value=float(data['current_stock']),step=5.,help=WHY['current_stock'])
            rop=st.number_input('Reorder point (ton)',min_value=0.,value=float(data['reorder_point']),step=5.,help=WHY['reorder_point'])
            daily=st.number_input('Kebutuhan harian (ton/hari)',min_value=.1,value=float(data['daily_demand']),step=.5,help=WHY['daily_demand'])
            trend=st.number_input('Perubahan permintaan (%)',min_value=-100.,max_value=500.,value=float(data['demand_change_pct']),step=5.,help=WHY['demand_change_pct'])
        with r:
            st.markdown('**02 — Gudang & pemasok**')
            lead=st.number_input('Lead time pemasok (hari)',min_value=0,value=int(data['lead_time_days']),step=1,help=WHY['lead_time_days'])
            warehouse=st.number_input('Utilisasi gudang (%)',min_value=0,max_value=100,value=int(data['warehouse_utilization_pct']),step=1,help=WHY['warehouse_utilization_pct'])
            opts=['Tersedia','Tidak tersedia']
            main=st.selectbox('Pemasok utama',opts,index=0 if data['main_supplier_available'] else 1,help=WHY['main_supplier_available'])
            backup=st.selectbox('Pemasok alternatif',opts,index=0 if data['backup_supplier_available'] else 1,help=WHY['backup_supplier_available'])
        submitted=st.form_submit_button('Analisis Sekarang  →',type='primary',use_container_width=True)
    if submitted:
        values=dict(current_stock=stock,reorder_point=rop,daily_demand=daily,demand_change_pct=trend,lead_time_days=lead,warehouse_utilization_pct=warehouse,main_supplier_available=main==opts[0],backup_supplier_available=backup==opts[0])
        try:
            st.session_state['result']=analyze(values); st.session_state['last_input']=values; st.session_state['chat_history']=[]
        except ValueError as exc:
            st.session_state.pop('result',None); st.session_state['chat_history']=[]; st.error(str(exc))
    result=st.session_state.get('result')
    if not result:
        html_view('<div class="sw-panel"><strong>Hasil akan muncul di sini</strong><small>Jalankan analisis untuk melihat status dan faktor penyebab.</small></div>'); return
    section('Inventory snapshot','Hasil analisis terakhir')
    status_view(result); metrics(result); comparisons(result)
    l,r=st.columns([1.15,1],gap='large')
    with l:
        section('Apa yang memengaruhi stok?','Penjelasan'); findings(result)
        scenario=stock_scenario(result)
        if scenario:
            section('Gambaran kecukupan','Skenario internal')
            html_view(f'<div class="sw-explain">Jika stok secara hipotetis menjadi <b>{fmt(scenario["input"]["current_stock"])} ton</b> dengan input lain tetap, cakupan menjadi <b>{fmt(scenario["metrics"]["coverage_days"])} hari</b> dan status menjadi <b>{esc(display_status(scenario))}</b>.</div>')
            st.caption('Bukan jumlah pemesanan optimal. Kapasitas dan ketersediaan pasokan belum diuji kelayakannya.')
    with r:
        section('Tindak lanjut','Saran tindakan'); actions(result)
        st.button('Tanya hasil ini  →',type='primary',use_container_width=True,on_click=goto,args=('Tanya StockWise',))
    st.caption('Prototipe berbasis aturan. Ambang model masih memerlukan validasi pakar atau literatur.')

def api_config():
    # Keys are read server-side, never sent to the browser or committed to GitHub.
    key=os.getenv('OPENAI_API_KEY','')
    model=os.getenv('OPENAI_MODEL','gpt-4.1-mini')
    try:
        key=st.secrets.get('OPENAI_API_KEY',key)
        model=st.secrets.get('OPENAI_MODEL',model)
    except FileNotFoundError:
        pass
    return str(key).strip(), str(model).strip() or 'gpt-4.1-mini'


def assistant_page():
    result=st.session_state.get('result')
    history=st.session_state.setdefault('chat_history',[])
    key,model=api_config()
    html_view('''<div class="sw-aihero"><div><div class="sw-overline">STOCKWISE / ASSISTANT</div><h1>Ruang untuk bertanya.</h1><p>Dari kondisi stok hingga ide dan pengetahuan umum — pilih topikmu dan mulai percakapan.</p></div><div class="sw-ai-art" aria-hidden="true"><svg width="154" height="100" viewBox="0 0 154 100" fill="none"><rect x="16" y="18" width="91" height="61" rx="20" fill="#cfe8d8" stroke="#5d9678"/><path d="M37 76l-5 13 19-11" fill="#cfe8d8" stroke="#5d9678"/><rect x="49" y="5" width="91" height="58" rx="19" fill="#193e33"/><path d="M115 59l10 12-24-9" fill="#193e33"/><circle cx="73" cy="34" r="4" fill="#d9f48b"/><circle cx="94" cy="34" r="4" fill="#d9f48b"/><circle cx="115" cy="34" r="4" fill="#d9f48b"/><path d="M14 8v10M9 13h10M143 82v12M137 88h12" stroke="#68a382" stroke-width="2" stroke-linecap="round"/></svg></div></div>''')
    left,right=st.columns([2.05,1],gap='large')
    chosen=None; chosen_mode=None
    with right:
        html_view('<div class="sw-mode-card"><div class="sw-overline">MODE PERCAKAPAN</div><strong>Pilih cara menjawab</strong><p>Otomatis mengenali topik. Kamu juga bisa memilih mode secara langsung.</p></div>')
        mode=st.selectbox('Mode jawaban',MODES,key='sw_hybrid_mode',label_visibility='collapsed')
        state='Siap dikonfigurasi' if key else 'Belum diaktifkan'
        html_view(f'<div class="sw-service"><span>● Sistem pakar lokal</span><b>Aktif</b></div><div class="sw-service"><span>✦ AI umum</span><b>{esc("API dikonfigurasi" if key else state)}</b></div>')
        if result:
            d=result['input']; fg,bg,label=tone(result)
            cov=d['current_stock']/d['daily_demand']; lead=d['lead_time_days']; width=min(100,100*cov/lead) if lead>0 else 100
            html_view(f'<div class="sw-chat-card"><span class="sw-tag">DATA ANALISIS TERAKHIR</span><h3>Polypropylene (PP)</h3><p>{esc(label)}</p><div class="sw-chat-mini"><span>Stok aktual<br><b>{fmt(d["current_stock"])} ton</b></span><span>Cakupan<br><b>{fmt(cov)} hari</b></span></div><div class="sw-chat-meter"><div style="width:{width:.2f}%;background:{"#d9f48b" if cov>=lead else "#f3a0a5"}"></div></div><p>Cakupan dibanding waktu tunggu {fmt(lead)} hari.</p></div>')
        else:
            html_view('<div class="sw-chat-card"><span class="sw-tag">KONTEKS STOK</span><h3>Belum ada analisis</h3><p>Mulai analisis untuk pertanyaan terkait kondisi persediaan aktual.</p></div>')
            st.button('Buka analisis  →',use_container_width=True,on_click=goto,args=('Analisis Persediaan',))
        if st.button('Percakapan baru',key='clear_hybrid',use_container_width=True): history.clear()
        st.caption(f'{sum(x.get("role")=="user" for x in history)} pertanyaan dalam sesi ini sebelum pengiriman berikutnya.')
        st.caption('AI umum menggunakan layanan eksternal jika diaktifkan. Jangan masukkan data sensitif. Hasil stok tidak dikirim otomatis.')
    with left:
        html_view('<div class="sw-chat-head"><div class="sw-chat-avatar">SW</div><div><strong>StockWise Assistant</strong><small>Asisten inventori & pengetahuan umum</small></div><span class="sw-chat-online">● Asisten lokal aktif</span></div>')
        conversation=st.container(height=420,border=True)
        with conversation:
            with st.chat_message('assistant',avatar='📦'):
                st.markdown('**Halo! Mau bahas apa hari ini?**\n\nAku bisa bantu memahami hasil analisis persediaan. Kamu juga bisa bertanya tentang materi kuliah, teknologi, atau topik lainnya melalui mode Umum.')
                html_view('<div class="sw-topicgrid"><div><b>01</b> Persediaan <small>Hasil analisis & tindakan</small></div><div><b>02</b> Belajar <small>Konsep & penjelasan</small></div><div><b>03</b> Ide <small>Teknologi & kreativitas</small></div></div>')
            for item in history:
                with st.chat_message(item['role'],avatar='📦' if item['role']=='assistant' else None):
                    if item['role']=='assistant':
                        st.caption('Sistem pakar · Forward chaining' if item.get('source','stock')=='stock' else ('AI umum · OpenAI' if item.get('ok',True) else 'AI umum · pemberitahuan'))
                    st.markdown(item['content'])
        html_view('<div class="sw-overline">MULAI DENGAN PERTANYAAN</div>')
        prompts=GENERAL_SUGGESTIONS if mode=='Umum' else SUGGESTIONS if mode=='Persediaan' else (SUGGESTIONS[0],SUGGESTIONS[3],GENERAL_SUGGESTIONS[0],GENERAL_SUGGESTIONS[1])
        cols=st.columns(2)
        for i,q in enumerate(prompts):
            if cols[i%2].button(q,key=f'quick_hybrid_{mode}_{i}',use_container_width=True):
                chosen=q; chosen_mode='Umum' if q in GENERAL_SUGGESTIONS else 'Persediaan'
        prompt=st.chat_input('Tulis pertanyaanmu di sini…',max_chars=1500,key='chat_hybrid')
        question=prompt or chosen
        if question and question.strip():
            question=question.strip()
            with conversation:
                with st.chat_message('user'): st.markdown(question)
                with st.chat_message('assistant',avatar='📦'):
                    with st.spinner('Menyiapkan jawaban…'):
                        reply=respond(question,result,mode=mode if prompt else chosen_mode,history=history,api_key=key,model=model)
                    st.caption('Sistem pakar · Forward chaining' if reply['source']=='stock' else ('AI umum · OpenAI' if reply['ok'] else 'AI umum · pemberitahuan'))
                    st.markdown(reply['content'])
            history.extend([{'role':'user','content':question,'source':reply['source'],'ok':reply['ok']},{'role':'assistant',**reply}])
        st.caption('Riwayat direset saat analisis persediaan baru dijalankan. AI umum tidak memiliki akses internet langsung.')

# Dropdown di header, tanpa sidebar dan tanpa halaman panduan.
brand,nav=st.columns([2.5,1],vertical_alignment='center')
with brand:
    html_view('''<div class="sw-logo"><div class="sw-mark"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M12 2 22 7.5 12 13 2 7.5 12 2Z M2 7.5v9L12 22l10-5.5v-9 M12 13v9 M7 5l10 5.5"/></svg></div><div><div class="sw-brand">Stock<span>Wise</span></div><div class="sw-sub">Raw material inventory</div></div></div>''')
with nav:
    page=st.selectbox('Navigasi',['Beranda','Analisis Persediaan','Tanya StockWise'],key='nav_v5',label_visibility='collapsed')
html_view('<div class="sw-topline"></div>')
{'Beranda':home,'Analisis Persediaan':analysis_page,'Tanya StockWise':assistant_page}[page]()
