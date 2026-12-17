"""Сборка документов из UTF-8. Запуск из любого каталога."""
from pathlib import Path
import tempfile, json, shutil, subprocess, re, sys, os
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.enum.text import WD_TAB_ALIGNMENT,WD_TAB_LEADER
from docx.enum.table import WD_ROW_HEIGHT_RULE as H
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pypdf import PdfReader
import diagrams

root=Path(__file__).resolve().parents[1]
src=root/'docs/source'
cfg=json.loads((src/'release.json').read_text(encoding='utf8'))
sample=dict(title='',author='',genre='',year=1852,id='0'*32)
base=len(json.dumps(sample,separators=(',',':')))
cfg.update(base=base,one=base+60,total=(base+60)*100+101)
def tag(name,**attrs):
    x=OxmlElement('w:'+name)
    for k,v in attrs.items(): x.set(qn('w:'+k),str(v))
    return x
def para(parent,s='',size=13,align=3,bold=False,before=0,after=5,leading=18,indent=0,style=None):
    p=parent.add_paragraph() if hasattr(parent,'add_paragraph') else parent
    if style:p.style=style
    a=p.paragraph_format
    a.space_before=Pt(before);a.space_after=Pt(after);a.line_spacing=Pt(leading)
    a.first_line_indent=Mm(indent);a.alignment=align
    a.keep_with_next=False;a.widow_control=False
    r=p.add_run(s);r.bold=bold;r.font.name='Times New Roman';r.font.size=Pt(size)
    r.font.color.rgb=RGBColor.from_string('000000')
    return p
def grid(widths,n,border=True,pad=75):
    t=d.add_table(rows=n,cols=len(widths));t.autofit=False;t.alignment=1
    pr=t._tbl.tblPr
    bd=tag('tblBorders')
    for edge in ('top','bottom','left','right','insideH','insideV'):
        bd.append(tag(edge,val='single' if border else 'nil',sz=5,color='000000'))
    pr.append(bd)
    m=tag('tblCellMar')
    for k in ('left','right','top','bottom'):m.append(tag(k,w=pad,type='dxa'))
    pr.append(m)
    for col,w in zip(t.columns,widths):
        col.width=Mm(w)
        for c in col.cells:c.width=Mm(w)
    return t
def height(row,v):
    row.height=Mm(v);row.height_rule=H.EXACTLY
def cell(c,s,z=11,a=1,b=False,l=None):
    c.vertical_alignment=1
    return para(c.paragraphs[0],s,z,a,b,0,0,l or z+2)
def first():
    s=d.sections[0];s.page_width=Mm(210);s.page_height=Mm(297)
    s.top_margin=Mm(10);s.bottom_margin=Mm(5)
    s.left_margin=Mm(5);s.right_margin=Mm(5)
    s.header_distance=Mm(4);s.footer_distance=Mm(3)
def cover(lu):
    t=grid([15,92.5,92.5],4,False,0)
    for row,h in zip(t.rows,[17,40,47,20]):height(row,h)
    cell(t.cell(0,1).merge(t.cell(0,2)),'[Ведомство при необходимости]',10)
    if lu:
        for i,k in enumerate(['СОГЛАСОВАНО','УТВЕРЖДАЮ'],1):
            cell(t.cell(1,i),k+'\n[Должность]\n___________      [И. О. Фамилия]\n«___» __________ 20___ г.',12,l=19)
    else:
        cell(t.cell(1,1),'УТВЕРЖДЕН\n'+code+'-ЛУ',11,l=17)
    cell(t.cell(2,1).merge(t.cell(2,2)),cfg['title']+'\n\n'+name+('\nЛИСТ УТВЕРЖДЕНИЯ' if lu else ''),14,b=True,l=20)
    cell(t.cell(3,1).merge(t.cell(3,2)),code+('-ЛУ' if lu else '')+'\n[Вид носителя данных]'+('' if lu else '\nЛистов '+str(count)),12,l=16)
    para(d,leading=1,after=0)
    t=grid([7,8,90,95],6,False,0)
    for i,(h,title) in enumerate(zip([35,25,25,35,25,1],['Подп. и дата','Инв. № дубл.','Взам. инв. №','Подп. и дата','Инв. № подл.',''])):
        height(t.rows[i],h)
        if i==5:continue
        for j in (0,1):
            c=t.cell(i,j);pr=c._tc.get_or_add_tcPr()
            bd=tag('tcBorders')
            for k in ('top','bottom','left','right'):bd.append(tag(k,val='single',sz=6))
            pr.append(bd);pr.append(tag('textDirection',val='btLr'))
            cell(c,'' if j else title,8.5,l=10)
    c=t.cell(0,2).merge(t.cell(3,2))
    c=t.cell(0,3).merge(t.cell(3,3))
    if lu:
        for i,k in enumerate(['Руководитель организации','Руководитель подразделения','Руководитель разработки','Исполнитель','Нормоконтролёр']):
            who=author if i==3 else '[И. О. Фамилия]'
            para(c if i else c.paragraphs[0],k+'\n___________      '+who+'\n«___» __________ 20___ г.',11,1,False,0,6,15)
    cell(t.cell(4,2).merge(t.cell(4,3)),cfg['year'],13)
    cell(t.cell(5,3),'',1,l=1)
    para(d,'Литера ______                   ',10,2,False,0,0,12)
def body(formal):
    s=d.add_section() if formal else d.sections[0]
    s.page_width=Mm(210);s.page_height=Mm(297)
    s.top_margin=Mm(25);s.bottom_margin=Mm(15)
    s.left_margin=Mm(20);s.right_margin=Mm(10);s.header_distance=Mm(5)
    s._sectPr.append(tag('pgNumType',start=2 if formal else 1))
    s.header.is_linked_to_previous=False
    p=para(s.header.paragraphs[0],size=12,align=1,leading=16,after=0)
    p._p.append(tag('fldSimple',instr='PAGE'))
    para(s.header,code,11,1,False,0,0,15)
def register():
    t=grid([8,20,20,20,20,20,25,25,15,12],29,True,12)
    for i,r in enumerate(t.rows):height(r,[10,6,19][i] if i<3 else 8)
    cell(t.cell(0,0).merge(t.cell(0,9)),'Лист регистрации изменений',13)
    cell(t.cell(1,1).merge(t.cell(1,4)),'Номера листов (страниц)',10)
    for i,k in enumerate(['Изм.','изменён-\nных','заменён-\nных','новых','аннули-\nрованных','Всего\nлистов\n(страниц)\nв докум.','№\nдокумента','Входящий №\nсопроводи-\nтельного доку-\nмента и дата','Подп.','Дата']):
        c=t.cell(2,i) if 1<=i<=4 else t.cell(1,i).merge(t.cell(2,i))
        cell(c,k,8.4)
def header(title,gap=0,sub=False):
    return para(d,title if sub else title.upper(),13 if sub else 14,0 if sub else 1,True,gap,31,18,12.5 if sub else 0,'Heading 2' if sub else 'Heading 1')
def table(spec,rows):
    n,title,widths=spec.split('|')
    para(d,'Таблица '+n+' — '+title,12,0,False,6,6,15)
    t=grid(list(map(int,widths.split(','))),len(rows),True,77)
    for i,row in enumerate(rows):
        vals=row.split('|');assert len(vals)==len(t.columns),row
        for j,(c,v) in enumerate(zip(t.rows[i].cells,vals)):
            cell(c,v,11.5,1 if not i or len(v)<10 else 0,i==0,14)
    t.rows[0]._tr.get_or_add_trPr().append(tag('tblHeader'))
def page(lines):
    i=0
    while i<len(lines):
        s=lines[i];i+=1
        if s.startswith('#'):
            header(s.split(' ',1)[1],0 if i==1 or lines[i-2].startswith('#') else 42,s.startswith('##'))
        elif s.startswith('@ '):
            a=i
            while i<len(lines) and '|' in lines[i] and not lines[i].startswith(('!','@')):i+=1
            table(s[2:],lines[a:i])
        elif s.startswith('!'):
            n,title,file,w=s[1:].split('|')
            para(d,title,12,1,True,4,7)
            p=d.add_paragraph();p.alignment=1
            p.add_run().add_picture(str(root/'docs/diagrams'/(file+'.png')),width=Mm(int(w)))
            para(d,'Рис. '+n,12,1,False,1,6)
        elif s.startswith('> '):
            p=para(d,s[2:],11,0,False,0,0,14,12.5)
            p.runs[0].font.name='Consolas'
        else:para(d,s,indent=12.5,align=0 if 'https://' in s else 3)
def newpage():
    para(d,leading=1,after=0).paragraph_format.page_break_before=True
def generate(key):
    global d,code,count,author,name
    d=Document()
    d.styles['Normal'].font.name='Times New Roman'
    d.styles['Normal'].font.size=Pt(12)
    blocks=(src/(key+'.txt')).read_text(encoding='utf8').strip().split('\n===\n')
    blocks=[[re.sub(r'\{(\w+)\}',lambda m:str(cfg[m[1]]),line) for line in b.splitlines()] for b in blocks]
    name,author,kind,*summary=blocks[0]
    formal=key!='report'
    count=len(blocks)+3 if formal else len(blocks)-1
    code=cfg['program']+' '+kind+' 01' if formal else 'ТРПО23-1     /     Тема № 7     /     Версия '+cfg['v']
    d.core_properties.title=name;d.core_properties.author=author
    first()
    if formal:
        cover(True);newpage();cover(False)
    body(formal)
    if formal:
        header('Аннотация')
        for s in summary:para(d,s,indent=12.5)
        newpage();header('Содержание')
        entries=[(s.split(' ',1)[1],i,s.startswith('##')) for i,b in enumerate(blocks[1:],4) for s in b if s.startswith('#')]
        for title,num,sub in entries+[('Лист регистрации изменений',count,False)]:
            p=para(d,title+'\t'+str(num),12,0,False,0,5,17,7 if sub else 0)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(177),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
    for j,b in enumerate(blocks[1:]):
        if formal or j:newpage()
        page(b)
    if formal:newpage();register()
    out=root/'docs'/('final' if formal else 'reports')
    out.mkdir(exist_ok=True,parents=True)
    file=out/(name.replace(' ','_')+'.docx')
    d.save(file)
    return file,count+int(formal)
if __name__=='__main__':
    items=[generate(k) for k in (sys.argv[1:] or ['tz','pz','op','report'])]
    exe=os.environ.get('SOFFICE') or shutil.which('soffice') or r'C:\Program Files\LibreOffice\program\soffice.com'
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'pdf'
        out.mkdir()
        subprocess.run([exe,'-env:UserInstallation='+(Path(tmp)/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',str(out),*[str(p) for p,n in items]],check=True,timeout=420)
        for p,n in items:
            shutil.copyfile(out/(p.stem+'.pdf'),p.with_suffix('.pdf'))
    bad=[]
    for f,n in items:
        pdf=PdfReader(f.with_suffix('.pdf'))
        print(f.name,len(pdf.pages),'/',n)
        if len(pdf.pages)!=n:bad.append(f.name)
    if bad:sys.exit('Проверьте границы страниц и содержание: '+str(bad))
