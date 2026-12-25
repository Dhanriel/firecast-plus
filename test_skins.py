"""Skins portáteis, molduras, botões, export/import .zip, NERV, Cyberpunk e Cidadela (sem tocar no Firecast)."""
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
            # Cyberpunk tambem carrega no editor com paths resolvidos
            cp = ed.carregar(root / 'skins/cyberpunk.json')
            assert Path(cp['login']).is_file() and Path(cp['chat']).is_file()

            # Taverna, Abismo e Terminal tambem carregam e validam todos os arquivos/XML
            for sn in ('taverna', 'abismo', 'terminal'):
                se = ed.carregar(root / f'skins/{sn}.json')
                assert all(Path(se[k]).is_file() for k in ('login', 'chat', 'painel', 'marca')), sn
                cfg_s = json.loads((root / f'skins/{sn}.json').read_text(encoding='utf-8'))
                for nome_arq, origem in cfg_s['arquivos'].items():
                    if origem:
                        assert (root / 'skins' / origem).is_file(), (sn, origem)
                        if origem.endswith('.xml'):
                            ET.parse(root / 'skins' / origem)

            # NERV: portabilidade, paineis e sidebar
            fcplus.HERE = str(tmp / 'primeiro')
            e = ed.carregar(root / 'skins/nerv.json')
            a, cfg = ed.montar(e)
            assert a == 'nerv' and cfg['editor']['painel'] == 'nerv/painel.png'
            assert all(not Path(cfg['editor'][k]).is_absolute() for k in ('login', 'chat', 'painel', 'marca'))
            for frame in (ed.FRAME_CHAT, ed.FRAME_PAINEL, ed.FRAME_SIDEBAR):
                xml = ET.parse(Path(fcplus.HERE) / 'skins' / cfg['arquivos'][frame])
                assert xml.find('.//source').attrib['url'].endswith('.png')
                assert cfg['arquivos']['precompiled/' + frame] is None
            for frame_p in (ed.FRAME_PAINEL, ed.FRAME_SIDEBAR):
                pxml = ET.parse(Path(fcplus.HERE) / 'skins' / cfg['arquivos'][frame_p])
                assert pxml.getroot().attrib.get('autoScaleX') == 'true'
                assert pxml.getroot().attrib.get('autoScaleY') == 'true'
                assert not any(r.attrib.get('bottom') == '2' for r in pxml.findall('.//rectangle'))
            xml = ET.parse(Path(fcplus.HERE) / 'skins' / cfg['arquivos'][ed.FRAME_CHAT])
            images = xml.findall('.//image')
            assert len(images) == 2
            assert images[0].attrib['overflowX'] == images[0].attrib['overflowY'] == 'tile'
            assert images[1].attrib['overflowX'] == images[1].attrib['overflowY'] == 'center'
            assert images[1].find('source').attrib['url'] == 'fcplus_marca.png'
            assert '$(bkg_color)' not in ET.tostring(xml.getroot()).decode()

            # Cidadela (MMORPG): carrega, monta todos os frames (moldura dupla, botoes metalicos, topbar, chat input),
            # exporta/importa zip e aplica em copia do resource.zip
            cid_e = ed.carregar(root / 'skins/cidadela.json')
            assert all(Path(cid_e[k]).is_file() for k in ('login', 'chat', 'painel', 'marca'))
            assert cid_e['estilo_borda'] == 'dupla' and cid_e['estilo_botao'] == 'metalico'
            ca, cid_cfg = ed.montar(cid_e)
            assert ca == 'cidadela'
            for fr in (ed.FRAME_CHAT, ed.FRAME_PAINEL, ed.FRAME_SIDEBAR, ed.FRAME_CHAT_INPUT,
                       ed.FRAME_TOPBAR, ed.FRAME_BTN, ed.FRAME_BTN_HOVER, ed.FRAME_BTN_DOWN):
                assert fr in cid_cfg['arquivos'], f'faltando {fr}'
                assert cid_cfg['arquivos']['precompiled/' + fr] is None
                ET.parse(Path(fcplus.HERE) / 'skins' / cid_cfg['arquivos'][fr])

            # Exportar/importar zip da Cidadela para outro PC
            zip_out = tmp / 'cidadela.zip'
            ed.exportar_zip(ca, zip_out)
            moved = tmp / 'outro_pc/skins'
            shutil.copytree(Path(fcplus.HERE) / 'skins', moved)
            shutil.rmtree(fcplus.HERE)
            fcplus.HERE = str(moved.parent)
            (moved / 'cidadela.json').unlink()
            shutil.rmtree(moved / 'cidadela')
            imp = ed.importar_zip(zip_out)
            cid_re = ed.carregar(imp)
            assert all(Path(cid_re[k]).is_file() for k in ('login', 'chat', 'painel', 'marca'))

            # Migracao de caminhos absolutos antigos (NERV)
            legacy = json.loads((moved / 'nerv.json').read_text(encoding='utf-8'))
            for k in ('login', 'chat', 'painel', 'marca'):
                legacy['editor'][k] = str(tmp / 'pc_antigo/nerv' / Path(e[k]).name)
            (moved / 'nerv.json').write_text(json.dumps(legacy), encoding='utf-8')
            assert Path(ed.carregar(moved / 'nerv.json')['painel']).is_file()

            # Aplica Cidadela numa copia do resource.zip
            _, cid_cfg = ed.montar(cid_re)
            fcplus.RES, fcplus.BAK, fcplus.ESTADO = (str(tmp / n) for n in ('resource.zip', 'original.zip', 'estado.json'))
            shutil.copyfile(original, fcplus.RES)
            fcplus.aplicar(cid_cfg)
            with zipfile.ZipFile(fcplus.RES) as z:
                assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
                assert all(i.compress_type == zipfile.ZIP_STORED for i in z.infolist())
                for nome, origem in cid_cfg['arquivos'].items():
                    if origem:
                        assert z.read(nome) == (moved / origem).read_bytes()
                    else:
                        assert nome not in z.namelist()

            ed.montar(dict(e, nome='Só cores', login='', chat='', painel='', marca=''))
            for invalido in (dict(e, intensidade=101), dict(e, forca_painel=-1), dict(e, ajuste='inválido'),
                             dict(e, chat=''), dict(e, marca=e['login']),
                             dict(e, estilo_borda='x'), dict(e, estilo_botao='x'), dict(e, arredondamento=99)):
                try:
                    ed.montar(invalido)
                    raise AssertionError('aceitou parametro inválido')
                except ValueError:
                    pass
        finally:
            fcplus.HERE, fcplus.RES, fcplus.BAK, fcplus.ESTADO = caminhos
    print('ok skins: NERV, Cyberpunk, Cidadela, molduras, botoes, zip, migracao e mudanca de PC')


if __name__ == '__main__':
    teste()
