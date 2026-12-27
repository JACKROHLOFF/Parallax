"""res.py FILE PICK...: settle the conflicts of FILE in order; o ours, t theirs, b both (ours first), r both (theirs first), n neither."""
import re, sys
p, picks = sys.argv[1], sys.argv[2:]; s = open(p).read(); i = 0
def f(m):
    global i; k = picks[i] if i < len(picks) else picks[-1]; i += 1
    return {'o': m[1], 't': m[3], 'b': m[1] + m[3], 'r': m[3] + m[1], 'n': ''}[k]
s = re.sub(r"<<<<<<< [^\n]*\n(.*?)\|\|\|\|\|\|\| [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", f, s, flags=re.S); open(p, 'w').write(s); print(p.split('/')[-1], i, "settled")
