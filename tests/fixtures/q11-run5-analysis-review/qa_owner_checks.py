"""Run the ten pinned analysis checks without runtime imports or pytest collection."""
import sys,json,types,tempfile
from pathlib import Path
from datetime import datetime
import qa_recompute as Q

def main():
    root=Q.OWN/'.scratch'/('q11-owner-tests-'+datetime.now().strftime('%H%M%S%f'));root.mkdir()
    for pkg in ('server','server.brain','server.brain.reviews'):
        module=types.ModuleType(pkg);module.__path__=[];sys.modules[pkg]=module
    parent=sys.modules['server.brain.reviews']
    for short in ('analyze_t570_run3','analyze_q11_run5'):
        name='server.brain.reviews.'+short;m=types.ModuleType(name);m.__package__='server.brain.reviews';sys.modules[name]=m;setattr(parent,short,m)
        exec(compile(Q.blob('server/brain/reviews/'+short+'.py'),'<pinned '+short+'>','exec'),m.__dict__)
    for rel,source in [('q11-run5-20261025/result.json.gz',Q.BASE+'result.json.gz'),('q8-20261025/result.json.gz','server/brain/reviews/q8-20261025/result.json.gz'),('q11-run5-20261025/analysis/latency-phases-cost.json',Q.BASE+'analysis/latency-phases-cost.json'),('q11-run5-20261025/analysis/latency.csv',Q.BASE+'analysis/latency.csv')]:
        p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(Q.blob(source))
    test=types.ModuleType('qa_pinned_owner_tests');test.__file__=str(root/'test_q11_run5_analysis.py')
    source=Q.blob('server/brain/reviews/test_q11_run5_analysis.py');exec(compile(source,test.__file__,'exec'),test.__dict__)
    passed=[]
    for name in ('test_pinned_raw_cohorts_and_independent_quantiles','test_phase_body_header_independent_and_no_prelude_in_latency','test_failed_pair_excluded_without_changing_planned_cohort','test_missing_arm_or_duplicate_rejected','test_historical_matching_case_not_schedule_position'):
        getattr(test,name)();passed.append(name)
    for failure in ('missing','duplicate','failed','order'):
        test.test_corrupt_phase_does_not_become_zero_or_get_hidden(failure);passed.append('corrupt_phase_'+failure)
    out=root/'rebuild';out.mkdir();test.test_rebuild_outputs_match(out);passed.append('test_rebuild_outputs_match')
    assert len(passed)==10 and not Q.BLOCKED
    return dict(checks_passed=len(passed),test_source_sha256=Q.sha(source),checks=passed,blocked_attempts=Q.BLOCKED,private_mapping_opened=False,po_contacted=False)
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))
