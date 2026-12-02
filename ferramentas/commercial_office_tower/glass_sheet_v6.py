"""Read-only nine-view sheet from real browser captures."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/commercial-office-tower/revision-06'
def main():
    target=OUT/'Inspecao nove vistas - estudo vidro.png'
    if target.exists():raise FileExistsError(target)
    views=[('overview','Prédio inteiro'),('entrance','Entrada'),('corner','Fachada'),('material','Frisos'),('glass','Vidro da fachada'),('lobby','Lobby'),('office','Escritório'),('stairs','Escada'),('roof','Cobertura')]
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',29)
    board=Image.new('RGB',(1920,1480),'#edf1f3');d=ImageDraw.Draw(board);d.text((18,10),'Inspeção gráfica — material do vidro apenas no visualizador',font=title,fill='#203944')
    for i,(name,label) in enumerate(views):
        im=Image.open(OUT/'qa-stage'/(name+'.png'));im.load();im=im.convert('RGB');im.thumbnail((624,434));x=8+(i%3)*640;y=56+(i//3)*474
        d.text((x,y),label,font=font,fill='#203944');board.paste(im,(x,y+32))
    board.save(target);print(target)
if __name__=='__main__':main()
