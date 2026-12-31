import re,math,datetime,sys,json,pathlib
def solve(i,s):
 l=s.splitlines(); a=l[0] if l else ''
 if i=='S01': return str(sum(c in 'aeiou' for c in a.lower()))+'\n'
 if i=='S02': return ' '.join(reversed(a.split()))+'\n'
 if i=='S03':
  x=a.replace(' ','').lower();return ('YES' if x==x[::-1] else 'NO')+'\n'
 if i=='S05':return '-'.join(a.split())+'\n'
 if i=='S06':
  parts=re.findall(r'([A-Za-z])([0-9]+)',a)
  return (''.join(c*int(n) for c,n in parts)+'\n') if all(1<=int(n)<=999 and not n.startswith('0') for c,n in parts) and ''.join(c+n for c,n in parts)==a else 'ERROR\n'
 if i=='S07':return str(a.find(l[1]))+'\n'
 if i=='S08':
  d=0
  for c in a:
   if c=='(':d+=1
   if c==')':d-=1
   if d<0:return 'NO\n'
  return ('YES' if d==0 else 'NO')+'\n'
 if i.startswith('A'):
  n=int(a.split()[0]); v=list(map(int,l[1].split())) if len(l)>1 else []
  if i=='A01':return str(n*(n+1)//2)+'\n'
  if i=='A02':return str(math.gcd(*map(int,a.split())))+'\n'
  if i=='A05':return (str(sorted(set(v))[-2]) if len(set(v))>=2 else 'NONE')+'\n'
  if i=='A06':
   k=int(a.split()[1]);w=v[k%len(v):]+v[:k%len(v)] if v else [];return ' '.join(map(str,w))+'\n'
  if i=='A07':
   best=cur=1 if v else 0
   for x,y in zip(v,v[1:]):cur=cur+1 if y>x else 1;best=max(best,cur)
   return str(best)+'\n'
  if i=='A09':return str(sum(x+y==int(a.split()[1]) for j,x in enumerate(v) for y in v[j+1:]))+'\n'
  if i=='A10':return str(sorted(v)[(n-1)//2])+'\n'
 if i.startswith('D'):
  if i=='D01':return str(sum(map(int,a.split())))+'\n'
  n=int(a.split()[0]);v=l[1:]
  if i=='D03':return str(sum(map(int,v)))+'\n'
  if i=='D04':return '\n'.join(reversed(v))+'\n'
  if i=='D05':return str(sum(int(x.split()[1])*(1 if x.startswith('credit ') else -1) for x in v))+'\n'
  if i=='D06':
   d={}
   for x in v:k,z=x.split();d[k]=d.get(k,0)+int(z)
   return '\n'.join(f'{k}:{z}' for k,z in d.items())+'\n'
  if i=='D07':return max(v,key=lambda x:int(x.split()[1])).split()[0]+'\n'
  if i=='D08':
   d={}
   for x in v:k,z=x.split();d[int(k)]=z
   return '\n'.join(f'{k}:{z}' for k,z in d.items())+'\n'
  if i=='D10':return str(sum(x!=y for x,y in zip(v,v[1:])))+'\n'
 if i.startswith('T'):
  dims=list(map(int,a.split()));rows,cols=dims[:2]; v=[list(map(int,x.split())) for x in l[1:]];m=v[:rows]
  if i=='T01':return '\n'.join(' '.join(str(x+y) for x,y in zip(u,w)) for u,w in zip(m,v[rows:]))+'\n'
  if i=='T03':
   m=v[:dims[0]];return '\n'.join(' '.join(str(sum(x*y for x,y in zip(u,w))) for w in zip(*v[dims[0]:])) for u in m)+'\n'
  if i=='T04':return ' '.join(str(sum(u)) for u in m)+'\n'
  if i=='T05':return '\n'.join(' '.join(str(m[x][y]+m[x+1][y]+m[x][y+1]+m[x+1][y+1]) for y in range(cols-1)) for x in range(rows-1))+'\n'
 if i=='E01':return str(int(a)*2)+'\n' if re.fullmatch(r'-?[0-9]+',a) and -2**31<=int(a)*2<2**31 else 'ERROR\n'
 if i=='E02':
  x,y=map(int,a.split());return ('ERROR' if y==0 else str((abs(x)//abs(y))*(-1 if (x<0)!=(y<0) else 1)))+'\n'
 if i=='E04':
  try:
   if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',a):raise ValueError()
   datetime.date.fromisoformat(a);return 'VALID\n'
  except ValueError:return 'ERROR\n'
 if i=='E05':
  st=[];out=[]
  for x in l[1:]:
   if x=='POP' and st:out.append(str(st.pop()))
   elif x.startswith('PUSH ') and re.fullmatch(r'-?[0-9]+',x[5:]) and -2**31<=int(x[5:])<2**31:st.append(int(x[5:]))
   else:out.append('ERROR');break
  return '\n'.join(out)+'\n'
if __name__=='__main__':
 p=pathlib.Path(__file__).with_name('tasks_dev.json'); tasks=json.loads(p.read_text())['tasks']; count=0
 for t in tasks:
  for x in t['tests']:
   got=solve(t['id'],x['stdin']); assert got==x['stdout'],(t['id'],x,got);count+=1
 print(f'{count}/{count} PASS')
