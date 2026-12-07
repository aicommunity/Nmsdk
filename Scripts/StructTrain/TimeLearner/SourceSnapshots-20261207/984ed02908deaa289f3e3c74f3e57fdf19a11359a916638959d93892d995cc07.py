import sys,time,json,traceback
sys.path.insert(0,'C:/Program Files/LibreOffice/program')
import uno
from com.sun.star.beans import PropertyValue

def prop(name,value):
 p=PropertyValue();p.Name=name;p.Value=value;return p
local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local);ctx=None
for i in range(80):
 try:ctx=resolver.resolve('uno:pipe,name='+sys.argv[1]+';urp;StarOffice.ComponentContext');break
 except Exception:time.sleep(.25)
assert ctx is not None;app=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx);doc=None
try:
 doc=app.loadComponentFromURL(uno.systemPathToFileUrl(sys.argv[2]),'_blank',0,(prop('Hidden',True),prop('ReadOnly',False),prop('UpdateDocMode',0),prop('MacroExecutionMode',4)));assert doc
 indexes=doc.getDocumentIndexes();created=False
 if indexes.getCount()==0:
  search=doc.createSearchDescriptor();search.SearchString='СОДЕРЖАНИЕ';heading=doc.findFirst(search);assert heading
  cursor=doc.Text.createTextCursorByRange(heading.getEnd());assert cursor.gotoNextParagraph(False)
  index=doc.createInstance('com.sun.star.text.ContentIndex');doc.Text.insertTextContent(cursor,index,False);created=True
 else:
  assert indexes.getCount()==1;index=indexes.getByIndex(0)
 index.Title='';index.CreateFromOutline=True;index.Level=2;index.IsProtected=False
 styles=doc.getStyleFamilies().getByName('ParagraphStyles');changed=[]
 spacing=uno.createUnoStruct('com.sun.star.style.LineSpacing');spacing.Mode=uno.getConstantByName('com.sun.star.style.LineSpacingMode.PROP');spacing.Height=150
 for name in styles.getElementNames():
  if name.startswith('Contents ')or name.startswith('Contents')and name[-1:].isdigit():
   style=styles.getByName(name);style.CharFontName='Times New Roman';style.CharHeight=14;style.ParaLineSpacing=spacing;changed.append(name)
 doc.refresh();doc.getTextFields().refresh();index.update();doc.refresh();doc.getTextFields().refresh();index.update()
 doc.storeAsURL(uno.systemPathToFileUrl(sys.argv[3]),(prop('FilterName','Office Open XML Text'),prop('Overwrite',False)))
 doc.storeToURL(uno.systemPathToFileUrl(sys.argv[4]),(prop('FilterName','writer_pdf_Export'),prop('Overwrite',False)))
 print(json.dumps(dict(indexes=indexes.getCount(),updated_TOC_styles=changed,render_copy_only=True,created_native_index_for_empty_import=created)))
finally:
 if doc is not None:doc.close(True)
 app.terminate()
