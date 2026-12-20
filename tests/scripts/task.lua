local file,pat,mode=arg[1],arg[2],arg[3]
if mode=="one" or mode=="empty" then
  local s=mode=="one" and "A" or ""
  local n=0
  for i=1,300000 do
    for _ in s:gmatch(pat) do n=n+1 end
  end
  print(n)
  return
end
local f=assert(io.open(file,"rb"))
local s=f:read("a")
f:close()
local n=0
if mode=="frequency" or mode=="full" then
  local words={}
  for w in s:gmatch(pat) do
    words[w]=(words[w] or 0)+1
    n=n+1
  end
  print(n,words.the)
  if mode=="full" then
    local keys={}
    for w in pairs(words) do keys[#keys+1]=w end
    table.sort(keys)
    for _,w in ipairs(keys) do print(w,words[w]) end
  end
else
  for _ in s:gmatch(pat) do n=n+1 end
  print(n)
end
