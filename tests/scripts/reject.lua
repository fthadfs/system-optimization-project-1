-- First request covers valid, invalid and embedded-zero patterns.
local s="a!b99 Cat\0z\n@"
local n=0
local function trial(p)
  n=n+1
  local ok,a=pcall(s:gmatch(p))
  if ok then
    if a then io.write(#a,":",a) else io.write("nil") end
  else io.write("err",a) end
  io.write("\n")
end
for ch in ("adAwspPDWScCgGlLuUxXzZ"):gmatch(".") do
  for _,tail in ipairs({"","+","*","?","-"}) do trial("%"..ch..tail) end
end
for j=0,255 do
  local c=string.char(j)
  trial("%"..c.."+")
  trial(c.."a+")
  trial("%a"..c)
end
print(n)
