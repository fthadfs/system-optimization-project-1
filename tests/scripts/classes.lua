-- All single-class "+" cases in the pinned Lua build, plus fallback shapes.
local pats={}
for c in ("acdglpsuwxz"):gmatch(".") do
  pats[#pats+1]="%"..c.."+"
  pats[#pats+1]="%"..c:upper().."+"
end
assert(#pats==22)
for _,pat in ipairs({"%a+!+","(%a+)","%a*","%a-","%a?","[%a%d]+","%s+%w+","%s+\0","%%+","%b()","%f[%a]%a+",""}) do
  pats[#pats+1]=pat
end
local bytes={}
for i=0,255 do bytes[#bytes+1]=string.char(i) end
local tests={"","a","X 2!/A\0z","\r\nA\t b!()","0ff7 0x29!",table.concat(bytes),string.rep("a",300),string.rep("\0",100)}
local n=0
for _,s in ipairs(tests) do
  for _,pat in ipairs(pats) do
    for _,i in ipairs({1,0,-1,-3,2,#s+1,#s+2}) do
      n=n+1
      local it=s:gmatch(pat,i)
      io.write(n,";")
      for v in it do io.write(#v,":",v) end
      assert(it()==nil)
      io.write("\n")
    end
  end
end
print("cases",n)
