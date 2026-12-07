import json
from html.parser import HTMLParser
from pathlib import Path
from django.conf import settings
from django.test import TestCase


class ResourceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for attr in ('src', 'href', 'srcset'):
            url = attrs.get(attr, '')
            if url.startswith('/static/game/'):
                self.resources.append(url.split('?')[0].removeprefix('/static/'))


class GamePortalTests(TestCase):
    def check_resources(self, response):
        parser = ResourceParser()
        parser.feed(response.content.decode())
        for resource in parser.resources:
            self.assertTrue((Path(settings.BASE_DIR) / 'game/static' / resource).is_file(), resource)

    def test_public_pages_share_the_design_and_have_valid_assets(self):
        for path in ['/', '/personajes/', '/novedades/', '/como-jugar/', '/mi-progreso/']:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'echo.css?v=48')
                self.assertContains(response, 'echo.js?v=44')
                self.assertContains(response, 'id="mobile-menu"')
                self.assertContains(response, 'class="button nav-account" type="button" data-dialog="loginModal"')
                self.assertNotContains(response, 'class="nav-download"')
                if path != '/':
                    self.assertContains(response, 'class="section-wrap editorial-hero')
                    self.assertContains(response, f'href="{path}" aria-current="page"', count=2)
                self.assertContains(response, 'id="loginModal"')
                self.assertContains(response, 'manifest.webmanifest')
                self.assertNotContains(response, 'bootstrap')
                self.check_resources(response)

    def test_home_shows_art_levels_and_real_download(self):
        response = self.client.get('/')
        for text in ['fondo_noche.webp', 'orn_sup.webp',
                     '<h1 id="portada-titulo">Primal Echo</h1>', 'El mundo despertó',
                     'Conoce a los personajes', 'Comienza el viaje',
                     'Valle del Eco', 'Claro del Despertar', 'Instalaciones abandonadas',
                     'Descargar juego', 'Windows de 64 bits · Archivo ZIP',
                     'class="kael-scene"', 'entrada.js?v=41']:
            self.assertContains(response, text)
        self.assertContains(
            response,
            'href="https://drive.google.com/drive/folders/1jy1PEtPReVMPjhLT0go1Bofo2ftWJBiB?usp=sharing"',
            count=1,
        )
        self.assertNotContains(response, 'avances-enemigos-y-cinematicas.zip')
        self.assertNotContains(response, 'rex-cinematic-wide.webp')
        self.assertNotContains(response, 'rex-cinematic-tall.webp')
        for duplicate in ('companeros-pixel-web.webp', 'id="habilidades"', 'id="guardianes"', 'id="brazalete"'):
            self.assertNotContains(response, duplicate)
        self.assertNotContains(response, 'guide-nav')
        self.assertContains(response, 'id="loginForm"')
        self.assertContains(response, 'id="registroForm"')

    def test_promotion_does_not_reveal_story_or_add_removed_lore(self):
        for path in ['/', '/personajes/', '/novedades/', '/como-jugar/']:
            response = self.client.get(path)
            for spoiler in ['eliminar a la humanidad', 'Sigue activa', 'conexión con NÉMESIS',
                            'pasado ligado a NÉMESIS', 'dinobot', 'templo', 'antes del núcleo',
                            'terminal.png', 'cristales.png']:
                self.assertNotContains(response, spoiler)

    def test_guide_has_keyboard_and_gamepad_and_local_subnavigation(self):
        response = self.client.get('/como-jugar/')
        self.assertContains(response, 'class="guide-nav"')
        for text in ['data-input-choice="keyboard"', 'data-input-choice="gamepad"',
                     'data-binding="keyboard"', 'data-binding="gamepad"',
                     'pad-a', 'pad-b', 'pad-x', 'pad-y', '<kbd>Ctrl</kbd>',
                     'Chips de memoria', 'id="supervivencia"']:
            self.assertContains(response, text)
        self.assertNotContains(response, '<table')
        self.assertContains(response, 'data-input-choice="gamepad"', count=1)
        self.assertContains(response, 'id="controles-brazalete"')
        self.assertContains(response, 'id="habilidades"')
        self.check_resources(response)

    def test_accounts_use_firebase_on_every_page(self):
        for path in ['/', '/personajes/', '/novedades/', '/como-jugar/', '/contacto/', '/mi-progreso/']:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'cuenta.js?v=1')
                self.assertContains(response, 'type="module"')
                self.assertContains(response, 'data-logout')
                self.assertContains(response, 'href="/mi-progreso/"')
                self.assertNotContains(response, 'action="/login/"')
                self.assertNotContains(response, 'action="/registro/"')
                self.check_resources(response)
        script = (Path(settings.BASE_DIR) / 'game/static/game/cuenta.js').read_text()
        for text in ["projectId: 'primal-echo-auth'", 'signInWithEmailAndPassword',
                     'createUserWithEmailAndPassword', "doc(db, 'jugadores', user.uid)",
                     'jefesDerrotados', 'nivelActual']:
            self.assertIn(text, script)

    def test_progress_page_has_every_saved_field(self):
        response = self.client.get('/mi-progreso/')
        for text in ['id="progreso-jugador"', 'data-vista="sin-sesion"', 'data-vista="sin-partida"',
                     'data-vista="partida"', 'data-jefe="Atlas"', 'data-jefe="Aeris"',
                     'data-jefe="CentinelaRex"', 'data-campo="nivel"', 'data-campo="checkpoint"',
                     'data-campo="frutas"', 'data-campo="nucleos"', 'data-campo="fragmentos"',
                     'data-campo="chips"', 'data-campo="llave"', 'data-lista="mejoras"',
                     'data-lista="piezas"', 'mi_progreso.css?v=3']:
            self.assertContains(response, text)

    def test_old_django_account_routes_are_gone(self):
        self.assertRedirects(self.client.get('/inicio2/'), '/mi-progreso/')
        self.assertRedirects(self.client.get('/logout/'), '/')
        self.assertEqual(self.client.post('/login/', {'usuario': 'x', 'password': 'y'}).status_code, 404)
        self.assertEqual(self.client.post('/registro/', {}).status_code, 404)

    def test_characters_show_the_four_guardians_and_orin(self):
        response = self.client.get('/personajes/')
        for text in ['Atlas', 'Aeris', 'Centinela Rex', 'NÉMESIS', 'Orin', 'atlas.webp', 'aeris.webp', 'orin.webp']:
            self.assertContains(response, text)
        for removed in ['Ala Cian', 'Ala Ámbar', 'explorador.webp']:
            self.assertNotContains(response, removed)
        self.check_resources(response)
        guide = self.client.get('/como-jugar/')
        self.assertContains(guide, 'Destello de Kiro')
        for anchor in ['id="tutorial"', 'id="valle"', 'id="instalaciones"']:
            self.assertContains(guide, anchor)

    def test_rex_has_one_profile_and_a_progress_status(self):
        characters = self.client.get('/personajes/')
        self.assertContains(characters, '<h3>Centinela Rex</h3>', count=1)
        self.assertContains(characters, 'centinela-rex-rugido.webp', count=1)
        self.assertContains(characters, 'href="/como-jugar/#supervivencia">Guía de combate')
        self.assertContains(characters, '>NÉMESIS</h3>', count=1)
        self.assertNotContains(characters, '>NÉMESIS</h2>')
        news = self.client.get('/novedades/')
        self.assertNotContains(news, 'centinela-rex-rugido.webp')
        self.assertContains(news, 'href="/personajes/#criaturas">Ver guardianes')
        progress = self.client.get('/mi-progreso/')
        self.assertContains(progress, 'data-jefe="CentinelaRex"', count=1)
        self.assertNotContains(progress, 'centinela-rex.webp')
        self.assertContains(characters, 'companeros-pixel-web.webp', count=1)
        for response in (characters, news, progress):
            self.assertNotContains(response, 'rex-cinematic-')
            self.check_resources(response)

    def test_manifest_and_offline_worker(self):
        root = Path(settings.BASE_DIR) / 'game/static'
        manifest = json.loads((root / 'game/manifest.webmanifest').read_text())
        self.assertEqual(manifest['start_url'], '/')
        self.assertEqual(manifest['display'], 'standalone')
        for icon in manifest['icons']:
            self.assertTrue((root / icon['src'].removeprefix('/static/')).is_file())
        offline = self.client.get('/offline/')
        self.assertContains(offline, 'Mando Xbox')
        self.assertContains(offline, 'Salto y doble salto')
        self.check_resources(offline)
        worker = self.client.get('/service-worker.js')
        self.assertEqual(worker['Content-Type'], 'application/javascript')
        self.assertEqual(worker['Service-Worker-Allowed'], '/')
        self.assertContains(worker, 'primal-echo-v49')
        for asset in ('echo.css?v=48', 'echo.js?v=44'):
            self.assertContains(offline, asset)
            self.assertContains(worker, asset)
        self.assertContains(worker, "request.method !== 'GET'")

    def test_entrance_sprite_assets_exist(self):
        root = Path(settings.BASE_DIR) / 'game/static/game/img/entrada'
        assets = ['kael-caminar.webp', 'kael-gestos.webp', 'kael-correr-asustado.webp']
        assets.append('atlas-embestida.png')
        for name in assets:
            self.assertTrue((root / name).is_file())
