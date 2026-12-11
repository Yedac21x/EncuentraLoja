from datetime import date

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from items.models import Category, Item
from notifications.models import Notification

from .models import DeliveryRecord, RecoveryRequest, RecoveryRequestHistory


class RecoveryWorkflowTests(TestCase):
    def setUp(self):
        call_command("ensure_categories")
        self.cat = Category.objects.get(name="Mochilas y bolsos")

        self.finder = User.objects.create_user(
            username="finder",
            email="finder@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.STUDENT,
        )
        self.requester = User.objects.create_user(
            username="owner_est",
            email="owner@encuentraloja.edu.ec",
            password="Password123!",
            first_name="Mateo",
            last_name="Rojas",
            institutional_id="1102233445",
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username="intruso",
            email="intruso@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.STUDENT,
        )
        self.staff = User.objects.create_user(
            username="staff_op",
            email="staffop@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.STAFF,
        )
        self.found_item = Item.objects.create(
            title="Mochila negra Lenovo",
            description="Encontrada en el auditorio principal.",
            publication_type=Item.PublicationType.FOUND,
            category=self.cat,
            location="Auditorio",
            incident_date=date.today(),
            contact_info="0991112222",
            author=self.finder,
            status=Item.Status.PUBLISHED,
        )

    def test_full_recovery_approval_and_delivery_workflow(self):
        # 1. Estudiante solicita recuperación
        self.client.force_login(self.requester)
        resp_create = self.client.post(
            reverse("recovery:create", args=[self.found_item.pk]),
            {
                "ownership_reason": "La olvidé tras la charla de ingeniería, tiene un llavero rojo.",
                "identifying_details": "Cierre lateral reparado y cuaderno de cálculo adentro.",
                "contact_phone": "0998887766",
            },
        )
        req = RecoveryRequest.objects.get(item=self.found_item, requester=self.requester)
        self.assertRedirects(resp_create, reverse("recovery:detail", args=[req.pk]))
        self.assertEqual(req.status, RecoveryRequest.RequestStatus.PENDING)

        self.found_item.refresh_from_db()
        self.assertEqual(self.found_item.status, Item.Status.IN_RECOVERY)
        self.assertEqual(RecoveryRequestHistory.objects.filter(recovery_request=req).count(), 1)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.staff,
                notification_type=Notification.NotificationType.RECOVERY_NEW,
            ).exists()
        )

        # 2. Estudiante no involucrado no puede ver la solicitud ni aprobarla
        self.client.force_login(self.other_student)
        self.assertEqual(self.client.get(reverse("recovery:detail", args=[req.pk])).status_code, 403)
        self.assertEqual(
            self.client.post(
                reverse("recovery:review", args=[req.pk]),
                {"decision": RecoveryRequest.RequestStatus.APPROVED},
            ).status_code,
            403,
        )

        # 3. Personal institucional aprueba la solicitud
        self.client.force_login(self.staff)
        resp_approve = self.client.post(
            reverse("recovery:review", args=[req.pk]),
            {
                "decision": RecoveryRequest.RequestStatus.APPROVED,
                "review_notes": "Verificadas las características descritas. Acércate a coordinación.",
            },
        )
        self.assertRedirects(resp_approve, reverse("recovery:detail", args=[req.pk]))
        req.refresh_from_db()
        self.assertEqual(req.status, RecoveryRequest.RequestStatus.APPROVED)
        self.assertEqual(RecoveryRequestHistory.objects.filter(recovery_request=req).count(), 2)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.requester,
                notification_type=Notification.NotificationType.RECOVERY_APPROVED,
            ).exists()
        )

        # 4. Personal institucional registra la entrega oficial
        resp_deliver = self.client.post(
            reverse("recovery:deliver_request", args=[req.pk]),
            {
                "recipient_name": "Mateo Rojas",
                "recipient_document": "1102233445",
                "final_status": DeliveryRecord.FinalStatus.DELIVERED,
                "notes": "Entregado con verificación de cédula.",
            },
        )
        self.assertRedirects(resp_deliver, reverse("recovery:detail", args=[req.pk]))
        req.refresh_from_db()
        self.found_item.refresh_from_db()
        self.assertEqual(req.status, RecoveryRequest.RequestStatus.COMPLETED)
        self.assertEqual(self.found_item.status, Item.Status.DELIVERED)
        self.assertEqual(DeliveryRecord.objects.filter(item=self.found_item).count(), 1)
        self.assertEqual(RecoveryRequestHistory.objects.filter(recovery_request=req).count(), 3)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.requester,
                notification_type=Notification.NotificationType.ITEM_DELIVERED,
            ).exists()
        )

    def test_staff_rejection_restores_item_status_and_notifies(self):
        self.client.force_login(self.requester)
        self.client.post(
            reverse("recovery:create", args=[self.found_item.pk]),
            {
                "ownership_reason": "Creo que es mía.",
                "identifying_details": "Sin detalles.",
                "contact_phone": "0990000000",
            },
        )
        req = RecoveryRequest.objects.get(item=self.found_item, requester=self.requester)

        self.client.force_login(self.staff)
        self.client.post(
            reverse("recovery:review", args=[req.pk]),
            {
                "decision": RecoveryRequest.RequestStatus.REJECTED,
                "review_notes": "Las características no coinciden.",
            },
        )
        req.refresh_from_db()
        self.found_item.refresh_from_db()
        self.assertEqual(req.status, RecoveryRequest.RequestStatus.REJECTED)
        self.assertEqual(self.found_item.status, Item.Status.PUBLISHED)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.requester,
                notification_type=Notification.NotificationType.RECOVERY_REJECTED,
            ).exists()
        )
