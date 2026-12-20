
local bytes={}
for i=0,255 do bytes[#bytes+1]=string.char(i) end
local cases={"","!","a","delicious@1840","cat!!!42ddd","a\0z\255B",table.concat(bytes),string.rep("z",4096),string.rep("!",4096)}
math.randomseed(284,901)
for j=1,80 do
  local a={}
  for i=1,math.random(1,100) do a[i]=string.char(math.random(0,255)) end
  cases[#cases+1]=table.concat(a)
end
local n=0
for _,s in ipairs(cases) do
  for _,p in ipairs({"%s+","%s+!+","%s+\0","%S+","%s*","(%s+)","%w+","%W+","%w+!+","%w+\0","(%w+)","%w*","%a+","%A+","%d+","%a+!+","%A+%d+","%A+d+","%a*","%a+%z","(%a+)","%a+\0","%a","", "a%a+", "%a-"}) do
    for _,offset in ipairs({1,0,-1,-5,2,#s,#s+1,#s+2}) do
      local it=s:gmatch(p,offset)
      n=n+1; io.write(n,";")
      for a in it do io.write(#a,":",a) end
      assert(it()==nil)
      io.write("\n")
    end
  end
end
local a=('Cat42dog!'):gmatch('%a+')
local b=('Cat42dog!'):gmatch('%d+')
assert(a()=='Cat' and b()=='42' and a()=='dog' and b()==nil and a()==nil)
local it=('a1_B2 xy! 99'):gmatch('%w+')
local other=('a1_B2 xy! 99'):gmatch('%d+')
assert(it()=='a1' and other()=='1' and it()=='B2' and other()=='2')
assert(it()=='xy' and it()=='99' and it()==nil and other()=='99' and other()==nil)
print("cases",n)

local p="%a+"
local text="Cat42  dog7!"
local a=text:gmatch(p)
assert(a()=="Cat")
p="%d+"
local d=text:gmatch(p)
local space=text:gmatch("%s+")
collectgarbage("collect")
assert(a()=="dog" and d()=="42" and space()=="  " and a()==nil and d()=="7")
local x=("a b\t\n!!\r\v\fZ"):gmatch("%s+")
assert(x()==" " and x()=="\t\n" and x()=="\r\v\f" and x()==nil)
print("switch OK")
