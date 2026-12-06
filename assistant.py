"""Asisten percakapan berbasis aturan dan hasil inferensi StockWise (tanpa API)."""
import re
from engine import WHY, THRESHOLDS, RULES, display_status, stock_scenario

SUGGESTIONS = ['Mengapa status stok saya seperti ini?', 'Apa tindak lanjut yang disarankan?',
               'Berapa hari stok bertahan?', 'Bagaimana agar stok kembali aman?']

def num(x):
    return f'{x:,.2f}'.rstrip('0').rstrip('.').replace(',', 'X').replace('.', ',').replace('X', '.')

def normalize(q):
    return ' '.join(re.findall(r'\w+', q.casefold()))

def answer(question, result=None):
    q = normalize(question)
    def has(*terms):
        return any(re.search(r'(?<!\w)' + re.escape(t) + r'(?!\w)', q) for t in terms)
    if not q:
        return 'Silakan ketik pertanyaan tentang persediaan bahan baku.'
    if q in {'hai','halo','hello','hi','selamat pagi','selamat siang','selamat malam','selamat sore'}:
        return 'Halo! Saya StockWise Assistant. Saya bisa menjelaskan status stok, risiko stockout, gudang, pemasok, dan tindak lanjut berdasarkan analisis terakhir.'
    if has('terima kasih','makasih') and len(q.split()) <= 4:
        return 'Sama-sama! Silakan tanyakan kembali jika ada hasil analisis yang belum jelas.'
    # Jawaban WHY untuk input, tetap tersedia sebelum analisis.
    fields = [(['reorder point','rop','batas pemesanan'],'reorder_point'),
              (['kebutuhan harian','permintaan harian','daily demand'],'daily_demand'),
              (['perubahan permintaan','tren permintaan'],'demand_change_pct'),
              (['lead time','waktu tunggu'],'lead_time_days'),
              (['utilisasi gudang','kapasitas gudang'],'warehouse_utilization_pct'),
              (['pemasok utama','supplier utama'],'main_supplier_available'),
              (['pemasok alternatif','pemasok cadangan','supplier alternatif'],'backup_supplier_available'),
              (['stok saat ini','stok aktual'],'current_stock')]
    matched = [(terms,key) for terms,key in fields if has(*terms)]
    if has('mengapa','kenapa','fungsi','tujuan','untuk apa','apa itu','pengertian','definisi') and (has('input','ditanyakan','diperlukan','digunakan','diisi','memasukkan','apa itu','definisi','pengertian','fungsi','tujuan','untuk apa')) and matched:
        return '\n\n'.join(WHY[key] for _,key in matched)
    if has('forward chaining','cara kerja ai','cara kerja sistem','metode','algoritma'):
        return 'StockWise mengubah input menjadi fakta, mencocokkannya dengan 10 aturan IF–THEN, lalu menambahkan fakta baru sampai tidak ada aturan aktif yang tersisa. Chatbot membaca hasil itu; tidak membuat keputusan pengganti mesin inferensi.'
    if has('jumlah optimal','kuantitas optimal','eoq','berapa harus pesan','berapa ton harus dipesan','berapa jumlah pemesanan','berapa ton yang harus dipesan'):
        return 'StockWise belum menghitung jumlah pemesanan optimal. Model hanya mengevaluasi kondisi persediaan. Kuantitas pesanan memerlukan analisis tambahan, termasuk kapasitas, biaya, dan pasokan.'
    if result is None:
        return 'Belum ada hasil analisis. Buka **Analisis Persediaan**, isi data, lalu klik **Analisis kondisi stok**. Setelah itu saya dapat menjawab sesuai kondisi stok Anda. Anda juga bisa bertanya tentang fungsi setiap input.'
    d, f, m, mem = (result[k] for k in ('input','initial_facts','metrics','memory'))
    coverage = d['current_stock']/d['daily_demand']; lead = d['lead_time_days']
    gap=max(0,lead-coverage)
    pos = f'Stok aktual **{num(d["current_stock"])} ton** dan ROP **{num(d["reorder_point"])} ton**. Stok '+('berada di bawah ROP.' if f['stock_below_rop'] else 'mencapai atau berada di atas ROP.')
    cov = f'Cakupan stok = {num(d["current_stock"])} ÷ {num(d["daily_demand"])} = **{num(coverage)} hari**. Lead time = **{num(lead)} hari**. '
    cov += (f'Ada potensi selisih **{num(gap)} hari** sebelum pasokan datang, dengan asumsi kebutuhan harian konstan dan tidak ada pasokan tambahan.' if gap else 'Cakupan stok tidak lebih pendek daripada lead time menurut input saat ini. Ini bukan jaminan ketersediaan pasokan.')
    def actions(keys=None):
        items=[x for x in result['recommendations'] if keys is None or x['key'] in keys]
        return '\n'.join(f'- **{x["title"]}:** {x["detail"]}' for x in items) if items else 'Tidak ada tindak lanjut khusus pada kategori ini yang dipicu oleh aturan saat ini. Tetap pantau kondisi aktual.'
    def status_reason():
        status = result['status']
        reason = {'KRITIS':cov,'MENDESAK':pos+f' Lead time {num(lead)} hari melebihi ambang prototipe {THRESHOLDS["lead_time_long_days"]} hari.', 'PERLU PENGADAAN':pos,'TERKENDALI':pos+' '+cov}[status]
        return f'**{display_status(result)}.** {reason}'
    if has('bagaimana agar','supaya aman','kembali aman','simulasi','what if','skenario','stok minimum','berapa stok','berapa ton agar','kebutuhan selama lead time'):
        s=stock_scenario(result)
        if not s:
            return status_reason()+' Tidak ada skenario kenaikan stok tambahan dari fungsi simulasi saat ini.'
        return (f'Skenario backend: jika stok menjadi **{num(s["input"]["current_stock"])} ton**, dengan input lain tetap, '
                f'cakupan menjadi **{num(s["metrics"]["coverage_days"])} hari** dan status menjadi **{display_status(s)}**. '
                'Ini skenario kecukupan, bukan jumlah pesanan optimal. Kapasitas gudang dan ketersediaan pemasok belum diuji kelayakannya.')
    if has('aturan','inferensi','penelusuran','bagaimana kesimpulan','bagaimana status','how') or any(has(r['id'].lower()) for r in RULES):
        selected=[r for r in RULES if has(r['id'].lower())]
        if selected:
            return '\n\n'.join(f'**{r["id"]} — {r["name"]} ({"aktif" if r["id"] in result["fired_rules"] else "tidak aktif"}):** {r["because"]} (dasar aturan, bukan pernyataan bahwa kondisi selalu terpenuhi).' for r in selected)
        trace=result['trace']
        return ('Aturan yang aktif secara berurutan:\n'+'\n'.join(f'- **{x["rule_id"]}:** {x["reason"]}' for x in trace)+f'\n\nHasil akhir: **{display_status(result)}**.') if trace else 'Tidak ada aturan yang aktif pada data terakhir. '+status_reason()
    if has('pemasok','supplier','pasokan') and not has('status','kritis','stockout','kehabisan','cakupan','bertahan','berapa hari'):
        return ('Pemasok utama **'+('tersedia' if d['main_supplier_available'] else 'tidak tersedia')+'**, pemasok alternatif **'+('tersedia' if d['backup_supplier_available'] else 'tidak tersedia')+'** berdasarkan input terakhir.\n\n'+actions({'use_backup_supplier','supplier_escalation','confirm_main_supplier'}))
    if has('gudang','utilisasi','kapasitas'):
        return f'Utilisasi gudang **{num(d["warehouse_utilization_pct"])}%**; ambang hampir penuh adalah > {THRESHOLDS["warehouse_nearly_full_pct"]}% pada prototipe. Gudang '+('melewati ambang tersebut.' if f['warehouse_nearly_full'] else 'tidak melewati ambang tersebut.')+'\n\n'+actions({'storage_review'})
    if has('permintaan','kebutuhan harian','demand') and not has('status','kritis','bertahan','cakupan','stockout','kehabisan'):
        return f'Kebutuhan harian **{num(d["daily_demand"])} ton/hari**; perubahan permintaan **{num(d["demand_change_pct"])}%**. '+('Permintaan meningkat menurut model.' if f['demand_increasing'] else 'Permintaan tidak meningkat menurut model.')+'\n\n'+actions({'large_order_review'})
    if has('rekomendasi','tindak lanjut','harus dilakukan','apa yang harus','tindakan','solusi','saran','pemesanan ulang','manajer'):
        return f'Berdasarkan status **{display_status(result)}**, berikut tindak lanjut evaluasi:\n\n'+actions()
    if has('status','kritis','aman','terkendali','perlu perhatian','mendesak','kesimpulan','hasil analisis'):
        return status_reason()
    if has('stockout','kehabisan','kekurangan','cakupan','coverage','bertahan','berapa hari','lead time','waktu tunggu','selisih'):
        return cov
    if has('rop','reorder point','batas pemesanan','stok saat ini','stok aktual'):
        return pos
    return 'Saya belum mengenali pertanyaan itu. Saya hanya menjawab seputar analisis StockWise. Coba tanyakan status stok, cakupan stok, risiko stockout, pemasok, gudang, aturan inferensi, atau tindak lanjut.'
