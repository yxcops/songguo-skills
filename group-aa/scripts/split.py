import json, re, sys
from fractions import Fraction
from collections import defaultdict

def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("字段或垫付人重复，请核对并汇总后再算")
        result[name] = value
    return result

def cents(s):
    if not isinstance(s, str) or not re.fullmatch(r'-?[0-9]+(?:\.[0-9]{1,2})?', s):
        raise ValueError("金额须为元字符串，最多两位小数")
    return int(Fraction(s)*100)

def valid(s):
    return isinstance(s, str) and s and s == s.strip()

def split(data):
    if not isinstance(data,dict) or set(data)-{'items','paid'} or not isinstance(data.get('items'),list) or not data['items']:
        raise ValueError("请核对项目及字段")
    shares, total = {}, 0
    due, excess = defaultdict(int), defaultdict(Fraction)
    for row in data['items']:
        if not isinstance(row,list) or len(row)!=3:
            raise ValueError("每项需要项目名、金额和人员名单")
        label, amount, names = row
        if not valid(label) or label in shares:
            raise ValueError("项目名缺失或重复")
        if not isinstance(names,list) or not names or not all(map(valid,names)) or len(set(names))!=len(names):
            raise ValueError(label+" 名单为空、无效或重复")
        n = cents(amount)
        if n < 0:
            raise ValueError("退款先冲抵原消费")
        total += n
        q,r = divmod(n,len(names))
        extra = set(sorted(names,key=excess.__getitem__)[:r])
        shares[label] = {}
        for p in names:
            v = q + (p in extra)
            shares[label][p] = v
            due[p] += v
            excess[p] += v-Fraction(n,len(names))
        assert sum(shares[label].values()) == n
    assert sum(due.values()) == total
    out = dict(total=total,shares=shares,due=due)
    if 'paid' in data:
        paid = data['paid']
        if not isinstance(paid,dict) or not all(map(valid,paid)):
            raise ValueError("请核对垫付人")
        net = dict(due)
        for p,v in paid.items():
            net[p] = net.get(p,0)-cents(v)
        if sum(net.values()):
            raise ValueError("垫付与支出不符，相差 %d 分"%sum(net.values()))
        moves = []
        for p in net:
            for t in net:
                if net[p]<=0: break
                if net[t]>=0: continue
                v = min(net[p],-net[t])
                moves.append([p,t,v])
                net[p] -= v
                net[t] += v
        assert not any(net.values())
        out['transfers'] = moves
    return out

if __name__ == '__main__':
    try:
        data = json.load(sys.stdin, object_pairs_hook=unique_fields)
        print(json.dumps(split(data), ensure_ascii=False))
    except ValueError as error:
        sys.exit(str(error))
