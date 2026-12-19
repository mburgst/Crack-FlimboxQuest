from pathlib import Path
import sys
a=Path(sys.argv[1]).read_bytes();b=Path(sys.argv[2]).read_bytes();start=int(sys.argv[3],16) if len(sys.argv)>3 else 0
end=int(sys.argv[4],16) if len(sys.argv)>4 else 65535
runs=[]
for i in range(start,end+1):
    if a[i]!=b[i]:
        if runs and i==runs[-1][-1]+1:runs[-1].append(i)
        else:runs.append([i])
print('different',sum(map(len,runs)))
for r in runs:
    print(f'{r[0]:04x}-{r[-1]:04x}',a[r[0]:min(r[-1]+1,r[0]+24)].hex(),b[r[0]:min(r[-1]+1,r[0]+24)].hex())
