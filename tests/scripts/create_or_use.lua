local job,pat,s,k=arg[1],arg[2],arg[3],tonumber(arg[4])
if job=="article" then
  local f=assert(io.open(s,"rb"))
  s=f:read("a"); f:close()
end
collectgarbage("collect")
local count,total=0,0
local t=os.clock()
if job=="create" then
  for i=1,k do local it=s:gmatch(pat); if it then count=count+1 end end
elseif job=="first" then
  for i=1,k do
    local it=s:gmatch(pat)
    local part=it()
    if part then count=count+1;total=total+#part end
  end
else
  for i=1,k do
    for word in s:gmatch(pat) do count=count+1;total=total+#word end
  end
end
print(count,total,("%.6f"):format(os.clock()-t))
