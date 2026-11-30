from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.http import HttpResponse

# Las cuentas de jugador viven en Firebase Authentication (las mismas del juego de PC
# y de la app de Android). El inicio de sesión, el registro y la lectura del progreso
# se hacen en el navegador con static/game/cuenta.js; Django solo sirve las páginas.


def inicio(request):
    return render(request, 'game/inicio.html')


def inicio2(request):
    # Ruta antigua de "bienvenida": ahora el progreso se ve en /mi-progreso/.
    return redirect('/mi-progreso/')


def mi_progreso(request):
    return render(request, 'game/mi_progreso.html')


def novedades(request):
    return render(request, 'game/novedades.html')


def personajes(request):
    return render(request, 'game/personajes.html')


def como_jugar(request):
    return render(request, 'game/como_jugar.html')


def contacto(request):
    return render(request, 'game/contacto.html')


def logout_view(request):
    # Enlace antiguo: la sesión de Firebase se cierra con el botón «Cerrar sesión» (data-logout).
    return redirect('/')


# PÁGINA SIN CONEXIÓN
def offline(request):
    return render(request, 'game/offline.html')


# SERVICE WORKER
def service_worker(request):

    contenido = render_to_string('game/service-worker.js')

    response = HttpResponse(contenido, content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'

    return response
