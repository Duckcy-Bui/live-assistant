import asyncio,io,json,unittest,sys
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from server.brain.test_runtime import RuntimeTests
from server.brain.ledger import BudgetLedger
from server.brain.testing_timers import ManualTimers
original=BudgetLedger.reserve_with_reason
async def slow(self,*a,**kw):
    await asyncio.sleep(.06)
    return await original(self,*a,**kw)
records=[]
for manual in (False,True):
 for i in range(3):
  test=RuntimeTests('test_fast_primary_no_hedge')
  create=test.engine
  if manual:
   def engine(provider,policy=None):
    e=create(provider,policy);e.timers=ManualTimers();return e
   test.engine=engine
  output=io.StringIO()
  with patch.object(BudgetLedger,'reserve_with_reason',slow):
   result=unittest.TextTestRunner(stream=output,verbosity=2).run(test)
  records.append(dict(manual_timer=manual,iteration=i,pass_=result.wasSuccessful(),log=output.getvalue()))
print(json.dumps(records,ensure_ascii=False,indent=2))
