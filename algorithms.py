import heapq
def merge_sort(a):
    if len(a)<2:return a[:]
    m=len(a)//2;l=merge_sort(a[:m]);r=merge_sort(a[m:]);o=[];i=j=0
    def k(x): return (x.get("deadline",""),-int(x.get("priority",0))) if isinstance(x,dict) else x
    while i<len(l) and j<len(r):
        if k(l[i])<=k(r[j]):o.append(l[i]);i+=1
        else:o.append(r[j]);j+=1
    return o+l[i:]+r[j:]
def knapsack(items,cap):
    C=int(cap*10);dp=[(0,[]) for _ in range(C+1)]
    for i,p in enumerate(items):
        w=int(float(p["weight"])*10);v=int(p["priority"])
        for c in range(C,w-1,-1):
            if dp[c-w][0]+v>dp[c][0]:dp[c]=(dp[c-w][0]+v,dp[c-w][1]+[i])
    ids=set(dp[C][1]);s=[p for i,p in enumerate(items) if i in ids]
    return s,sum(float(p["weight"]) for p in s),sum(int(p["priority"]) for p in s)
def dijkstra(g,s):
    d={x:float("inf") for x in g};d[s]=0;q=[(0,s)]
    while q:
        x,u=heapq.heappop(q)
        if x!=d[u]:continue
        for v,w in g[u].items():
            if x+w<d[v]:d[v]=x+w;heapq.heappush(q,(d[v],v))
    return {k:(round(v,2) if v<float("inf") else None) for k,v in d.items()}
def path(g,s,t):
    d={x:float("inf") for x in g};prev={};d[s]=0;q=[(0,s)]
    while q:
        x,u=heapq.heappop(q)
        if u==t:break
        if x!=d[u]:continue
        for v,w in g[u].items():
            if x+w<d[v]:d[v]=x+w;prev[v]=u;heapq.heappush(q,(d[v],v))
    if d[t]==float("inf"):raise ValueError(f"No connected road path: {s} to {t}")
    p=[t]
    while p[-1]!=s:p.append(prev[p[-1]])
    return p[::-1],d[t]
def nearest_neighbour(g,s,stops):
    todo=set(stops);r=[s];total=0;u=s
    while todo:
        opts=[]
        for v in todo:
            try:p,d=path(g,u,v);opts.append((d,v,p))
            except ValueError:pass
        if not opts:raise ValueError("Some destinations are disconnected.")
        d,v,p=min(opts);total+=d;r+=p[1:];u=v;todo.remove(v)
    if u!=s:p,d=path(g,u,s);r+=p[1:];total+=d
    return r,total
