"""Mesin inferensi StockWise; aturan terpisah di knowledge_base.json."""
import json
import math
from pathlib import Path
from copy import deepcopy

KB = json.loads(Path(__file__).with_name('knowledge_base.json').read_text(encoding='utf-8'))
RULES = KB['rules']
THRESHOLDS = KB['thresholds']
EXAMPLE_DATA = dict(current_stock=120.0, reorder_point=200.0, daily_demand=15.0,
                    demand_change_pct=15.0, lead_time_days=21,
                    warehouse_utilization_pct=90, main_supplier_available=False,
                    backup_supplier_available=True)
WHY = {
 'current_stock':'Menentukan jumlah stok yang tersedia dan lama stok mencukupi.',
 'reorder_point':'Batas persediaan yang memicu evaluasi pemesanan ulang.',
 'daily_demand':'Dasar menghitung cakupan stok dalam hari.',
 'demand_change_pct':'Menilai apakah kebutuhan bahan baku meningkat.',
 'lead_time_days':'Membandingkan waktu kedatangan pasokan dengan cakupan stok.',
 'warehouse_utilization_pct':'Menilai ruang penyimpanan saat kebutuhan pemesanan meningkat.',
 'main_supplier_available':'Menilai ketersediaan sumber pasokan utama.',
 'backup_supplier_available':'Menilai ketersediaan alternatif apabila sumber utama terkendala.'}
ACTIONS = {
 'reorder_required':('Pemesanan ulang','Tinjau kebutuhan material dan mulai rencanakan pengadaan ulang.'),
 'large_order_review':('Jumlah pemesanan','Evaluasi kebutuhan tambahan; sistem tidak menghitung kuantitas optimal.'),
 'urgent_procurement':('Prioritas pengadaan','Koordinasikan kemungkinan percepatan pengiriman.'),
 'storage_review':('Kapasitas gudang','Periksa ruang penyimpanan sebelum mempertimbangkan pesanan lebih besar.'),
 'use_backup_supplier':('Pemasok alternatif','Konfirmasi ketersediaan bahan dan waktu pengiriman dari pemasok alternatif.'),
 'manager_approval':('Koordinasi manajer','Ajukan evaluasi pengadaan mendesak dan kemungkinan pesanan lebih besar.'),
 'stockout_risk':('Risiko kekurangan bahan','Tinjau mitigasi agar produksi tidak terhenti sebelum pasokan datang.'),
 'supplier_escalation':('Kendala pemasok','Laporkan ketidaktersediaan pemasok utama dan cadangan.'),
 'confirm_main_supplier':('Jadwal pemasok utama','Konfirmasi kemampuan pemasok memenuhi waktu kedatangan yang dibutuhkan.')}

def build_facts(data):
    numeric=['current_stock','reorder_point','daily_demand','demand_change_pct','lead_time_days','warehouse_utilization_pct']
    if not all(math.isfinite(data[k]) for k in numeric):
        raise ValueError('Data angka harus bernilai hingga.')
    if data['daily_demand'] <= 0:
        raise ValueError('Kebutuhan harian harus lebih besar dari nol.')
    if any(data[k]<0 for k in ('current_stock','reorder_point','lead_time_days')):
        raise ValueError('Stok, reorder point, dan lead time tidak boleh negatif.')
    if not 0<=data['warehouse_utilization_pct']<=100:
        raise ValueError('Utilisasi gudang harus 0–100%.')
    coverage=data['current_stock']/data['daily_demand']
    lead=data['lead_time_days']
    facts=dict(stock_below_rop=data['current_stock']<data['reorder_point'],
        demand_increasing=data['demand_change_pct']>THRESHOLDS['demand_increase_pct'],
        long_lead_time=lead>THRESHOLDS['lead_time_long_days'],
        warehouse_nearly_full=data['warehouse_utilization_pct']>THRESHOLDS['warehouse_nearly_full_pct'],
        coverage_below_lead_time=coverage<lead,
        main_supplier_unavailable=not data['main_supplier_available'],
        backup_supplier_available=data['backup_supplier_available'])
    metrics=dict(coverage_days=round(coverage,2),lead_time_days=lead,gap_days=round(max(0,lead-coverage),2))
    return facts,metrics

def matches(rule,memory):
    return all(k in memory and memory[k]==v for k,v in rule['if'].items())

def forward_chaining(initial_facts):
    memory=dict(initial_facts); fired=set(); trace=[]
    while True:
        eligible=[r for r in RULES if r['id'] not in fired and matches(r,memory)]
        if not eligible: break
        rule=eligible[0]; before=dict(memory); added={}
        for k,v in rule['then'].items():
            if k in memory and memory[k]!=v:
                raise ValueError(f'Konflik aturan {rule["id"]} pada fakta {k}.')
            if k not in memory:
                memory[k]=v; added[k]=v
        fired.add(rule['id'])
        trace.append(dict(step=len(trace)+1,rule_id=rule['id'],rule_name=rule['name'],
            conflict_set=[r['id'] for r in eligible],conditions=dict(rule['if']),added_facts=added,
            memory_before=before,memory_after=dict(memory),reason=rule['because']))
    return dict(memory=memory,trace=trace,fired_rules=[x['rule_id'] for x in trace])

def analyze(data):
    initial,metrics=build_facts(data)
    inference=forward_chaining(initial); memory=inference['memory']
    status=('KRITIS' if memory.get('stockout_risk') else 'MENDESAK' if memory.get('urgent_procurement') else
            'PERLU PENGADAAN' if memory.get('reorder_required') else 'TERKENDALI')
    return dict(input=deepcopy(data),initial_facts=initial,metrics=metrics,status=status,
        recommendations=[dict(key=k,title=t,detail=d) for k,(t,d) in ACTIONS.items() if memory.get(k)],**inference)

def display_status(result):
    return {'KRITIS':'Stok kritis','MENDESAK':'Perlu perhatian','PERLU PENGADAAN':'Perlu perhatian','TERKENDALI':'Stok aman menurut model'}[result['status']]

def stock_scenario(result):
    """Skenario internal satu variabel, bukan jumlah pesanan atau prediksi."""
    data=dict(result['input'])
    if result['status']=='TERKENDALI': return None
    target=max(data['reorder_point'],data['daily_demand']*data['lead_time_days'])
    # Pembulatan ke atas jika representasi float menyebabkan rasio sedikit di bawah lead time.
    if target/data['daily_demand']<data['lead_time_days']:
        target=math.nextafter(target, math.inf)
    if target<=data['current_stock']: return None
    data['current_stock']=target
    return analyze(data)
