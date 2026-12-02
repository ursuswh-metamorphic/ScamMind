from common import *
rows=list(csv.DictReader((ROOT/'results/final_selection.csv').open(encoding='utf-8-sig')))
affected={r['dataset'] for r in csv.DictReader((ROOT/'results/leakage_analysis.csv').open(encoding='utf-8-sig'))}
for row in rows:
 if row['dataset'] in affected:
  row['leakage_gate']='FAIL';row['conditional_role']+='; observed cross-split text collisions; quarantine supplied split and regroup source calls'
table('results/final_selection.csv',rows)
print('Final gates updated using measured cross-split collisions')
