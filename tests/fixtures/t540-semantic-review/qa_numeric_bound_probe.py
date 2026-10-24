"""Chạy riêng với giới hạn RAM; chỉ gọi parser số, không mạng/key/model."""
import json,resource,sys
from decimal import Decimal
from server.brain.t540_pricing import parse_pricing,selected_binding
resource.setrlimit(resource.RLIMIT_AS,(192*1024*1024,192*1024*1024))
exponent=sys.argv[1] if len(sys.argv)>1 else '1000000000'
assert exponent in {'1000000000','-1000000000'}
raw=(' {"pricing_version":"fixture","groups":[{"name":"claude_code_max","ratio":1,"models":'
     '[{"name":"claude-haiku-5-5","quotaType":0,"input":1e'+exponent+
     ',"completion":5,"cacheRead":0.25,"cacheWrite":1.25,"price":0}]}]}').encode()
try:
 selected_binding(parse_pricing(raw),model='claude-haiku-5-5',group='claude_code_max')
except (ValueError,MemoryError,OverflowError) as e:
 print(json.dumps({'type':type(e).__name__,'bounded_fixture':True,'ram_limit_mib':192,'network':False}))
else: print(json.dumps({'type':'ACCEPTED','bounded_fixture':True,'network':False}))
