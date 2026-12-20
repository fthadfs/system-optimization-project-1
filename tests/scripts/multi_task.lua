local mode,pat,path=arg[1],arg[2],arg[3]
if mode=="tiny" then
  local s,n=path,0
  for i=1,300000 do
    for w in s:gmatch(pat) do n=n+#w end
  end
  print(n)
  return
end
local f=assert(io.open(path,"rb"))
local s=f:read("a")
f:close()
if mode=="all" then
  for w in s:gmatch(pat) do io.write(#w,":",w) end
elseif mode=="count" then
  local n,b=0,0
  for w in s:gmatch(pat) do n=n+1; b=b+#w end
  print(n,b)
else
  error("bad task")
end
