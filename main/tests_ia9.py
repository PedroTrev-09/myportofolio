from django.contrib.auth.models import Group, User
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from main.models import Experience


class ExperienceTokenTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser('ia9-owner', 'owner@example.com', 'test-password')
        cls.editor = User.objects.create_user('ia9-editor', password='test-password')
        cls.editor.groups.add(Group.objects.create(name='Editor'))
        cls.visitor = User.objects.create_user('ia9-visitor', password='test-password')

    def test_public_reads_token_creation_and_revoked_token(self):
        url = reverse('api:experience-list')
        self.assertEqual(self.client.get(url).status_code, 200)
        payload = {'title': 'Mobile experience', 'category': 'volunteer', 'location': 'Lombok',
                   'description': 'A useful activity', 'started_at': '2026-01-10', 'ended_at': None}
        self.assertEqual(self.client.post(url, payload, format='json').status_code, 401)
        token = Token.objects.create(user=self.owner)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, 201)
        detail = reverse('api:experience-detail', args=[response.data['id']])
        self.assertTrue(Experience.objects.filter(pk=response.data['id']).exists())
        self.client.credentials()
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertIsNone(self.client.get(detail).data['ended_at'])
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        token.delete()
        self.assertEqual(self.client.post(url, payload, format='json').status_code, 401)
        self.assertEqual(Experience.objects.count(), 1)

    def test_tokens_preserve_owner_editor_permissions_and_date_validation(self):
        url = reverse('api:experience-list')
        payload = {'title': 'Experience', 'category': 'research', 'location': 'Jakarta',
                   'description': 'Research activity', 'started_at': '2026-01-10', 'ended_at': '2026-01-09'}
        for user in (self.visitor, self.editor, self.owner):
            self.client.credentials(HTTP_AUTHORIZATION=f'Token {Token.objects.create(user=user).key}')
            self.assertEqual(self.client.post(url, payload, format='json').status_code, 400 if user == self.owner else 403)
        self.assertEqual(Experience.objects.count(), 0)
