"""Skins portáteis e imagens nos painéis, sem tocar na instalação do Firecast."""
import json
from pathlib import Path
import shutil
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import editor_skins as ed
import fcplus


def teste():
    root = Path(fcplus.HERE)
    original = fcplus.original()
    caminhos = fcplus.HERE, fcplus.RES, fcplus.BAK, fcplus.ESTADO
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        try:
            fcplus.HERE = str(tmp / 'primeiro')
            e = ed.carregar(root / 'skins/nerv.json')
            a, cfg = ed.montar(e)
            assert a == 'nerv' and cfg['editor']['painel'] == 'nerv/painel.png'
            assert all(not Path(cfg['editor'][k]).is_absolute() for k in ('login', 'chat', 'painel', 'marca'))
            for frame in (ed.FRAME_CHAT, ed.FRAME_PAINEL):
                xml = ET.parse(Path(fcplus.HERE) / 'skins' / cfg['arquivos'][frame])
                assert xml.find('.//source').attrib['url'].endswith('.png')
                assert cfg['arquivos']['precompiled/' + frame] is None
            xml = ET.parse(Path(fcplus.HERE) / 'skins' / cfg['arquivos'][ed.FRAME_CHAT])
            images = xml.findall('.//image')
            assert len(images) == 2
            assert images[0].attrib['overflowX'] == images[0].attrib['overflowY'] == 'tile'
            assert images[1].attrib['overflowX'] == images[1].attrib['overflowY'] == 'center'
            assert images[1].find('source').attrib['url'] == 'fcplus_marca.png'
            assert '$(bkg_color)' not in ET.tostring(xml.getroot()).decode()
            moved = tmp / 'outro_pc/skins'
            shutil.copytree(Path(fcplus.HERE) / 'skins', moved)
            shutil.rmtree(fcplus.HERE)
            e = ed.carregar(moved / 'nerv.json')
            assert all(Path(e[k]).is_file() for k in ('login', 'chat', 'painel', 'marca'))
            # Migra também o formato antigo com caminhos absolutos de outro computador.
            legacy = json.loads((moved / 'nerv.json').read_text(encoding='utf-8'))
            for k in ('login', 'chat', 'painel', 'marca'):
                legacy['editor'][k] = str(tmp / 'pc_antigo/nerv' / Path(e[k]).name)
            (moved / 'nerv.json').write_text(json.dumps(legacy), encoding='utf-8')
            assert Path(ed.carregar(moved / 'nerv.json')['painel']).is_file()
            fcplus.HERE = str(moved.parent)
            a, cfg = ed.montar(e)
            fcplus.RES, fcplus.BAK, fcplus.ESTADO = (str(tmp / n) for n in ('resource.zip', 'original.zip', 'estado.json'))
            shutil.copyfile(original, fcplus.RES)
            fcplus.aplicar(cfg)
            with zipfile.ZipFile(fcplus.RES) as z:
                assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
                for nome, origem in cfg['arquivos'].items():
                    if origem:
                        assert z.read(nome) == (moved / origem).read_bytes()
                    else:
                        assert nome not in z.namelist()
            ed.montar(dict(e, nome='Só cores', login='', chat='', painel='', marca=''))
            for invalido in (dict(e, intensidade=101), dict(e, forca_painel=-1), dict(e, ajuste='inválido'),
                             dict(e, chat=''), dict(e, marca=e['login'])):
                try:
                    ed.montar(invalido)
                    raise AssertionError('aceitou intensidade/ajuste inválido')
                except ValueError:
                    pass
        finally:
            fcplus.HERE, fcplus.RES, fcplus.BAK, fcplus.ESTADO = caminhos
    print('ok skins: NERV, painéis, migração e mudança de PC')


if __name__ == '__main__':
    teste()
