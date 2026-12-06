import unittest
from itertools import product
from engine import analyze,EXAMPLE_DATA,forward_chaining,stock_scenario

class EngineTests(unittest.TestCase):
    def test_example(self):
        r=analyze(EXAMPLE_DATA)
        self.assertEqual(r['status'],'KRITIS'); self.assertEqual(r['metrics']['coverage_days'],8)
        self.assertEqual(r['metrics']['gap_days'],13)
        self.assertEqual(r['fired_rules'],['R01','R02','R03','R04','R05','R06','R07','R09'])
        s=stock_scenario(r); self.assertEqual(s['input']['current_stock'],315); self.assertEqual(s['status'],'TERKENDALI')
    def test_statuses(self):
        d=dict(EXAMPLE_DATA,current_stock=150,daily_demand=5,lead_time_days=10)
        self.assertEqual(analyze(d)['status'],'PERLU PENGADAAN')
        self.assertEqual(analyze(dict(d,lead_time_days=21))['status'],'MENDESAK')
        self.assertEqual(analyze(dict(d,current_stock=200))['status'],'TERKENDALI')
        self.assertEqual(analyze(dict(d,current_stock=200,daily_demand=20,lead_time_days=21))['status'],'KRITIS')
    def test_boundaries(self):
        r=analyze(dict(EXAMPLE_DATA,current_stock=210,reorder_point=210,daily_demand=15,lead_time_days=14,warehouse_utilization_pct=85,demand_change_pct=0))
        self.assertFalse(any(r['initial_facts'][k] for k in ['stock_below_rop','long_lead_time','warehouse_nearly_full','demand_increasing','coverage_below_lead_time']))
    def test_all_binary_combinations(self):
        keys=['stock_below_rop','demand_increasing','long_lead_time','warehouse_nearly_full','coverage_below_lead_time','main_supplier_unavailable','backup_supplier_available']
        for a,b,c,d,e,f,g in product([False,True],repeat=7):
            r=forward_chaining(dict(zip(keys,(a,b,c,d,e,f,g))))
            reorder=a or e; large=reorder and b; urgent=(reorder and c) or e
            expected=dict(reorder_required=reorder,large_order_review=large,urgent_procurement=urgent,storage_review=large and d,use_backup_supplier=urgent and f and g,manager_approval=large and urgent,stockout_risk=e,supplier_escalation=reorder and f and not g,confirm_main_supplier=urgent and not f)
            for k,v in expected.items(): self.assertEqual(r['memory'].get(k,False),v,(keys,k))
    def test_invalid(self):
        with self.assertRaises(ValueError): analyze(dict(EXAMPLE_DATA,daily_demand=0))

if __name__=='__main__': unittest.main(verbosity=2)
