import re,sys
for line in sys.stdin:
 line=re.sub(r'\x1b\[[0-9;]*[a-zA-Z]','',line)
 line=re.sub(r'/home/[^/\s]+|[\w+.-]+@[\w.-]+\.[a-zA-Z]{2,}|sk-[A-Za-z0-9_-]{12,}|(?i:bearer\s+)[^\s]+','[redacted]',line)
 if re.search(r'(?i)(?:X-API-KEY|api[_ -]?key|Authorization|[?&](?:key|token)=|password|cookie:)',line):line='[sensitive line removed]\n'
 print(line,end='',flush=True)
