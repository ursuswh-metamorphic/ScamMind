"""Small NumPy MinHash/LSH; avoids optional SciPy native extensions.

64 universal hash permutations over SHA1-derived 32-bit ngram hashes.
16 bands x 4 rows; candidate threshold is advisory, exact Jaccard validates.
"""
import hashlib,random
import numpy as np
from collections import defaultdict
class MinHash:
 def __init__(self,num_perm=64,seed=42):
  rng=random.Random(seed);self.a=np.array([rng.randrange(1,2**31) for _ in range(num_perm)],dtype=np.uint64);self.b=np.array([rng.randrange(0,2**31) for _ in range(num_perm)],dtype=np.uint64);self.sig=np.full(num_perm,2**32-1,dtype=np.uint64)
 def update(self,data):
  h=int.from_bytes(hashlib.sha1(data).digest()[:4],'little');self.sig=np.minimum(self.sig,(self.a*h+self.b)%np.uint64(4294967291))
class MinHashLSH:
 def __init__(self,threshold=.65,num_perm=64):self.bands=[defaultdict(set) for _ in range(16)]
 def keys(self,m):return [m.sig[i*4:(i+1)*4].tobytes() for i in range(16)]
 def query(self,m):
  found=set()
  for b,key in zip(self.bands,self.keys(m)):found.update(b.get(key,set()))
  return found
 def insert(self,key,m):
  for b,v in zip(self.bands,self.keys(m)):b[v].add(key)
