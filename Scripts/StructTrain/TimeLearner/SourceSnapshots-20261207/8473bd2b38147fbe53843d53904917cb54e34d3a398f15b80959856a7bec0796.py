import sys,time,json
sys.path.insert(0,'C:/Program Files/LibreOffice/program')
import uno
from com.sun.star.beans import PropertyValue
local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
ctx=None
for i in range(60):
 try:ctx=resolver.resolve('uno:pipe,name='+sys.argv[1]+';urp;StarOffice.ComponentContext');break
 except Exception:time.sleep(.25)
assert ctx is not None
app=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
p=[]
for key,value in [('Hidden',True),('ReadOnly',True),('UpdateDocMode',0),('MacroExecutionMode',4)]:
 v=PropertyValue();v.Name=key;v.Value=value;p.append(v)
doc=app.loadComponentFromURL(uno.systemPathToFileUrl(sys.argv[2]),'_blank',0,tuple(p))
assert doc
try:print(json.dumps(dict(indexes=doc.getDocumentIndexes().getCount(),fields=doc.getTextFields().getCount()if hasattr(doc.getTextFields(),'getCount')else None)))
finally:doc.close(True);app.terminate()
