"""Схемы для пояснительной записки. Координаты в условных единицах."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,os
folder = Path(__file__).resolve().parents[1]/'docs/diagrams'
folder.mkdir(exist_ok=True)
font = os.getenv('DIAGRAM_FONT','arial.ttf' if os.name=='nt' else 'DejaVuSans.ttf')
def start(h):
    global canvas,pen
    canvas=Image.new('RGB',(1800,2*h),'white')
    pen=ImageDraw.Draw(canvas)
def label(x,y,t,z=28):
    pen.multiline_text((2*x,2*y),t,font=ImageFont.truetype(font,z*2),fill='black',anchor='mm',align='center',spacing=6)
def node(x,y,t,kind='box',w=354,h=84):
    a,b=x*2,y*2
    if kind=='choice':
        pen.polygon([(a-w,b),(a,b-h),(a+w,b),(a,b+h)],outline='black',width=4)
    elif kind=='io':
        pen.polygon([(a-w+42,b-h),(a+w,b-h),(a+w-42,b+h),(a-w,b+h)],outline='black',width=4)
    else:
        pen.rounded_rectangle((a-w,b-h,a+w,b+h),radius=h if kind=='end' else 0,outline='black',width=4)
    label(x,y,t)
def arrow(*pts):
    pen.line([(x*2,y*2) for x,y in pts],fill='black',width=4)
    (a,b),(x,y)=pts[-2:]
    t=math.atan2(y-b,x-a)
    pen.polygon([(x*2,y*2)]+[(x*2-30*math.cos(t+i),y*2-30*math.sin(t+i)) for i in [-.42,.42]],fill='black')
start(396)
node(450,56,'index.html и style.css\nФорма и карточки',w=520,h=104)
node(450,200,'script.js\nСобытия, проверка и вывод',w=520,h=104)
node(450,344,'localStorage\nhome-library.v1',w=520,h=102)
for y,a,b in [(108,'Ввод','Вывод'),(252,'Запись','Чтение')]:
    arrow((320,y),(320,y+40));arrow((580,y+40),(580,y))
    label(205,y+20,a,24);label(690,y+20,b,24)
canvas.save(folder/'architecture.png')
start(950)
node(230,40,'Начало','end',260,66)
node(230,149,'Чтение формы','io')
node(230,288,'Поля верны?','choice',436,130)
node(230,463,'Подготовка\nнового массива',w=382,h=100)
node(230,634,'Запись\nуспешна?','choice',436,146)
node(230,790,'Обновление списка',w=390)
node(230,909,'Конец','end',250,58)
node(696,288,'Ошибка ввода','io',348)
node(696,634,'Конфликт или\nошибка записи','io',382,106)
for y in [288,634]:
    arrow((448,y),(532 if y==288 else 515,y))
    label(482,y-22,'Нет',23)
    node(696,y+124,'Конец','end',250,58)
    arrow((696,y+(42 if y==288 else 53)),(696,y+95))
for a,b in [(73,107),(191,223),(353,413),(513,561),(707,748),(832,880)]:
    arrow((230,a),(230,b))
    if a in (353,707): label(267,(a+b)//2,'Да',23)
canvas.save(folder/'save.png')
