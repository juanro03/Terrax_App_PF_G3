"""Comprueba que la API pida sesión y que cada productor acceda solo a lo suyo."""
import shutil
import tempfile
from unittest import mock

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from campos.models import Campo
from lotes.models import Campania, Cobertura, Cosecha, Lote, Siembra
from productos.models import Producto
from reportes.models import Anotacion, Reporte
from tareas.models import Tarea
from usuarios.models import NotificacionMora, Usuario

MEDIA = tempfile.mkdtemp()
CLAVE = "Clave-De-Prueba-1"


@override_settings(MEDIA_ROOT=MEDIA)
class PermisosTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        cls.ana = cls.crear_usuario("ana")
        cls.beto = cls.crear_usuario("beto")
        cls.admin = cls.crear_usuario("jefa", rol="admin")
        cls.campo = Campo.objects.create(
            nombre="Campo de Ana", provincia="Córdoba", localidad="Río Cuarto", propietario=cls.ana
        )
        cls.campo_beto = Campo.objects.create(
            nombre="Campo de Beto", provincia="Córdoba", localidad="Villa María", propietario=cls.beto
        )
        cls.lote = Lote.objects.create(nombre="L1", campo=cls.campo, area=10, estado="cosechado")
        cls.lote_beto = Lote.objects.create(nombre="L2", campo=cls.campo_beto, area=5)
        siembra = dict(
            cultivo="Soja", variedad="X", densidad=1, unidad_densidad="Kg/Ha", ventana_cosecha="2026-04-01"
        )
        cls.siembra = Siembra.objects.create(lote=cls.lote, fecha="2026-01-01", **siembra)
        cls.cosecha = Cosecha.objects.create(lote=cls.lote, fecha="2026-04-02", rinde="3")
        cls.cobertura = Cobertura.objects.create(
            lote=cls.lote, fecha="2025-06-01", cultivo="Centeno", variedad="Y", densidad=1
        )
        cls.campania = Campania.objects.create(lote=cls.lote, fecha_siembra="2025-01-01", **siembra)
        cls.tarea = Tarea.objects.create(lote=cls.lote, tipo="riego", fecha="2026-01-10")
        cls.reporte = Reporte.objects.create(
            productor=cls.ana, campo=cls.campo, lote=cls.lote, nombre="NDVI",
            tipo_reporte="NDVI", archivo_pdf="reportes/x.pdf",
        )
        cls.anotacion = Anotacion.objects.create(
            lote=cls.lote, x_pct=1, y_pct=1, texto="maleza", creado_por=cls.ana
        )
        cls.producto = Producto.objects.create(
            nombre="Propio", tipo="T", categoria="HERBICIDAS", propietario=cls.ana
        )
        cls.producto_comun = Producto.objects.create(nombre="Común", tipo="T", categoria="HERBICIDAS")

    @staticmethod
    def crear_usuario(nombre, rol="productor"):
        return Usuario.objects.create_user(
            username=nombre, email=f"{nombre}@terrax.test", password=CLAVE, rol=rol
        )

    def como(self, usuario):
        self.client.force_authenticate(usuario)

    def rutas_de_ana(self):
        return [
            f"/api/campos/{self.campo.pk}/",
            f"/api/lotes/{self.lote.pk}/",
            f"/api/siembras/{self.siembra.pk}/",
            f"/api/cosechas/{self.cosecha.pk}/",
            f"/api/coberturas/{self.cobertura.pk}/",
            f"/api/campanias/{self.campania.pk}/",
            f"/api/tareas/{self.tarea.pk}/",
            f"/api/reportes/{self.reporte.pk}/",
            f"/api/lotes/{self.lote.pk}/anotaciones/{self.anotacion.pk}/",
            f"/api/productos/{self.producto.pk}/",
            f"/api/usuarios/{self.ana.pk}/",
        ]

    # ---------- Sin sesión ----------
    def test_sin_sesion_no_se_accede_a_nada(self):
        rutas = self.rutas_de_ana()
        for ruta in rutas:
            coleccion = ruta.rstrip("/").rsplit("/", 1)[0] + "/"
            for metodo, url in [
                ("get", coleccion), ("post", coleccion), ("get", ruta),
                ("put", ruta), ("patch", ruta), ("delete", ruta),
            ]:
                with self.subTest(metodo=metodo, url=url):
                    self.assertEqual(getattr(self.client, metodo)(url).status_code, 401)

    def test_sin_sesion_acciones_especiales(self):
        lote, ana = self.lote.pk, self.ana.pk
        for metodo, url in [
            ("post", f"/api/usuarios/{ana}/cambiar-password/"),
            ("patch", f"/api/usuarios/{ana}/desactivar/"),
            ("patch", f"/api/usuarios/{ana}/activar/"),
            ("post", "/api/notificar/"),
            ("get", "/api/notificaciones-mora/"),
            ("delete", "/api/notificaciones-mora/eliminar/"),
            ("get", "/dashboard/stats/"),
            ("get", f"/api/lotes/por-campo/{self.campo.pk}/"),
            ("get", f"/api/lotes/{lote}/alertas/"),
            ("get", f"/api/siembras/por-lote/{lote}/"),
            ("get", f"/api/coberturas/por-lote/{lote}/"),
            ("get", f"/api/campanias/por-lote/{lote}/"),
            ("get", f"/api/campanias/ultima/{lote}/"),
            ("post", f"/api/campanias/finalizar/{lote}/"),
            ("post", f"/siembras/finalizar/{lote}/"),
            ("get", f"/api/trazabilidad/?lote={lote}&inicio=2025-01-01&fin=2027-01-01"),
            ("get", f"/api/reportes/{self.reporte.pk}/anotaciones/"),
            ("post", "/api/solicitar-servicio/"),
        ]:
            with self.subTest(url=url):
                self.assertEqual(getattr(self.client, metodo)(url).status_code, 401)

    def test_login_y_renovacion_siguen_publicos(self):
        r = self.client.post("/api/auth/login/", {"email": self.ana.email, "password": CLAVE})
        self.assertEqual(r.status_code, 200)
        nuevo = self.client.post("/api/auth/refresh/", {"refresh": r.data["refresh"]})
        self.assertEqual(nuevo.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {nuevo.data['access']}")
        self.assertEqual(self.client.get("/api/usuarios/me/").data["email"], self.ana.email)

    def test_recuperar_password_sigue_publico(self):
        r = self.client.post("/api/auth/password_reset/", {"email": self.ana.email})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

    # ---------- Un productor frente a datos de otro ----------
    def test_productor_no_accede_a_datos_ajenos(self):
        self.como(self.beto)
        for ruta in self.rutas_de_ana():
            for metodo in ("get", "patch", "delete"):
                with self.subTest(metodo=metodo, ruta=ruta):
                    r = getattr(self.client, metodo)(ruta)
                    self.assertIn(r.status_code, (403, 404))

    def test_listados_no_muestran_datos_ajenos(self):
        self.como(self.beto)
        lote = self.lote.pk
        for url in [
            "/api/siembras/", "/api/cosechas/", "/api/coberturas/", "/api/campanias/",
            "/api/tareas/", "/api/reportes/", f"/api/lotes/{lote}/anotaciones/",
            f"/api/lotes/por-campo/{self.campo.pk}/", f"/api/cosechas/?lote={lote}",
            f"/api/reportes/{self.reporte.pk}/anotaciones/",
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).data, [])
        self.assertEqual([c["id"] for c in self.client.get("/api/campos/").data], [self.campo_beto.pk])
        self.assertEqual([x["id"] for x in self.client.get("/api/lotes/").data], [self.lote_beto.pk])
        self.assertEqual([u["id"] for u in self.client.get("/api/usuarios/").data], [self.beto.pk])

    def test_acciones_sobre_lote_ajeno(self):
        self.como(self.beto)
        lote = self.lote.pk
        for metodo, url in [
            ("get", f"/api/siembras/por-lote/{lote}/"),
            ("get", f"/api/coberturas/por-lote/{lote}/"),
            ("get", f"/api/campanias/por-lote/{lote}/"),
            ("get", f"/api/campanias/ultima/{lote}/"),
            ("get", f"/api/lotes/{lote}/alertas/"),
            ("post", f"/api/campanias/finalizar/{lote}/"),
            ("get", f"/api/trazabilidad/?lote={lote}&inicio=2025-01-01&fin=2027-01-01"),
        ]:
            with self.subTest(url=url):
                self.assertEqual(getattr(self.client, metodo)(url).status_code, 404)
        self.assertTrue(Siembra.objects.filter(pk=self.siembra.pk).exists())

    def test_no_se_puede_cargar_en_lote_ajeno(self):
        self.como(self.beto)
        lote = self.lote.pk
        cultivo = {"lote": lote, "fecha": "2026-05-01", "cultivo": "c", "variedad": "v", "densidad": "1"}
        casos = [
            ("/api/tareas/", {"lote": lote, "tipo": "riego", "fecha": "2026-01-01"}),
            ("/api/cosechas/", {"lote": lote, "fecha": "2026-05-01", "rinde": "3"}),
            ("/api/coberturas/", cultivo),
            ("/api/siembras/", {**cultivo, "unidad_densidad": "Kg/Ha", "ventana_cosecha": "2026-09-01"}),
            ("/api/campanias/", {**cultivo, "fecha_siembra": "2026-05-01", "unidad_densidad": "Kg/Ha", "ventana_cosecha": "2026-09-01"}),
            ("/api/lotes/", {"campo": self.campo.pk, "nombre": "z", "area": "1"}),
            (f"/api/lotes/{lote}/anotaciones/", {"lote": lote, "x_pct": 1, "y_pct": 1, "texto": "t"}),
            (f"/api/lotes/{lote}/anotaciones/", {"lote": self.lote_beto.pk, "x_pct": 1, "y_pct": 1, "texto": "t"}),
        ]
        for url, datos in casos:
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, datos).status_code, 400)
        # Tampoco mover algo propio a un lote o campo ajeno
        propia = Tarea.objects.create(lote=self.lote_beto, tipo="riego", fecha="2026-01-01")
        self.assertEqual(self.client.patch(f"/api/tareas/{propia.pk}/", {"lote": lote}).status_code, 400)
        r = self.client.patch(f"/api/lotes/{self.lote_beto.pk}/", {"campo": self.campo.pk})
        self.assertEqual(r.status_code, 400)

    # ---------- Lo que un productor no puede hacer ----------
    def test_productor_no_se_hace_admin(self):
        self.como(self.beto)
        r = self.client.patch(f"/api/usuarios/{self.beto.pk}/", {"rol": "admin", "first_name": "Alberto"})
        self.assertEqual(r.status_code, 200)
        self.beto.refresh_from_db()
        self.assertEqual((self.beto.rol, self.beto.first_name), ("productor", "Alberto"))

    def test_productor_no_usa_funciones_de_admin(self):
        self.como(self.beto)
        for metodo, url in [
            ("post", "/api/usuarios/"),
            ("delete", f"/api/usuarios/{self.beto.pk}/"),
            ("patch", f"/api/usuarios/{self.ana.pk}/desactivar/"),
            ("patch", f"/api/usuarios/{self.ana.pk}/activar/"),
            ("post", "/api/notificar/"),
            ("get", "/api/notificaciones-mora/"),
            ("delete", "/api/notificaciones-mora/eliminar/"),
            ("get", "/dashboard/stats/"),
            ("post", "/api/reportes/"),
        ]:
            with self.subTest(url=url):
                self.assertEqual(getattr(self.client, metodo)(url).status_code, 403)
        self.assertEqual(
            self.client.post(
                f"/api/usuarios/{self.ana.pk}/cambiar-password/", {"nueva": "x", "confirmar": "x"}
            ).status_code, 404,
        )
        self.ana.refresh_from_db()
        self.assertTrue(self.ana.check_password(CLAVE) and self.ana.is_active)

    def test_productor_ve_pero_no_modifica_sus_reportes(self):
        self.como(self.ana)
        url = f"/api/reportes/{self.reporte.pk}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.patch(url, {"nombre": "z"}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)

    def test_productos_propios_y_catalogo_comun(self):
        self.como(self.beto)
        self.assertEqual([p["id"] for p in self.client.get("/api/productos/").data], [self.producto_comun.pk])
        self.assertEqual(self.client.delete(f"/api/productos/{self.producto_comun.pk}/").status_code, 403)
        r = self.client.post("/api/productos/", {"nombre": "N", "tipo": "T", "categoria": "HERBICIDAS", "propietario": self.ana.pk})
        self.assertEqual((r.status_code, r.data["propietario"]), (201, self.beto.pk))
        self.assertEqual(self.client.delete(f"/api/productos/{r.data['id']}/").status_code, 204)

    # ---------- El uso normal sigue funcionando ----------
    def test_productor_usa_lo_suyo(self):
        self.como(self.ana)
        for ruta in self.rutas_de_ana():
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 200)
        lote = self.lote.pk
        r = self.client.post("/api/tareas/", {"lote": lote, "tipo": "riego", "fecha": "2026-01-01"})
        self.assertEqual(r.status_code, 201)
        r = self.client.post(f"/api/lotes/{lote}/anotaciones/", {"lote": lote, "x_pct": 1, "y_pct": 1, "texto": "t"})
        self.assertEqual((r.status_code, r.data["creado_por"]), (201, self.ana.pk))
        r = self.client.get(f"/api/trazabilidad/?lote={lote}&inicio=2025-01-01&fin=2027-01-01")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get("/api/trazabilidad/").data, [])
        r = self.client.post("/api/campos/", {"nombre": "n", "provincia": "p", "localidad": "l"})
        self.assertEqual((r.status_code, r.data["propietario"]), (201, self.ana.pk))
        r = self.client.post("/api/lotes/", {"campo": r.data["id"], "nombre": "nuevo", "area": "2"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.post(f"/api/campanias/finalizar/{lote}/").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/lotes/{lote}/").status_code, 204)

    def test_admin_accede_y_gestiona_todo(self):
        self.como(self.admin)
        for ruta in self.rutas_de_ana():
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 200)
        self.assertEqual(len(self.client.get("/api/usuarios/").data), 3)
        self.assertEqual(self.client.get("/dashboard/stats/").status_code, 200)
        r = self.client.post("/api/usuarios/", {
            "email": "n@terrax.test", "username": "n", "first_name": "N", "last_name": "N",
            "password": CLAVE, "rol": "admin",
        })
        self.assertEqual((r.status_code, r.data["rol"]), (201, "admin"))
        r = self.client.post("/api/reportes/", {
            "productor": self.ana.pk, "campo": self.campo.pk, "lote": self.lote.pk, "nombre": "n",
            "tipo_reporte": "NDVI", "archivo_pdf": SimpleUploadedFile("r.pdf", b"%PDF-1.4"),
        })
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.patch(f"/api/usuarios/{self.ana.pk}/desactivar/").status_code, 200)
        self.assertEqual(self.client.patch(f"/api/usuarios/{self.ana.pk}/activar/").status_code, 200)
        # El cliente de pruebas de Django 4.2 no puede copiar plantillas en Python 3.14+
        with mock.patch("usuarios.views.render_to_string", return_value="<p>Aviso</p>"):
            r = self.client.post("/api/notificar/", {"usuario_id": self.ana.pk})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(NotificacionMora.objects.count(), 1)
        self.assertEqual(self.client.delete(f"/api/productos/{self.producto_comun.pk}/").status_code, 204)
