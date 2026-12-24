from accounts.models import Role, User

from .base import PASSWORD, DormAssistTestCase


class RegistrationTests(DormAssistTestCase):
    data = {
        'full_name': 'New Student', 'student_id': 'T-900', 'email': 'New@Test.test',
        'phone': '+86 555 0199', 'password': PASSWORD,
    }

    def register(self, **changes):
        return self.client.post('/api/auth/register/', {**self.data, **changes})

    def test_student_can_register_with_hashed_password(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data)
        user = User.objects.get(email='new@test.test')
        self.assertTrue(user.password.startswith('bcrypt_sha256$'))
        self.assertTrue(user.check_password(PASSWORD))

    def test_privileged_fields_from_the_client_are_ignored(self):
        self.assertEqual(self.register(role='administrator', is_active=False).status_code, 201)
        user = User.objects.get(email='new@test.test')
        self.assertEqual((user.role, user.is_active), (Role.STUDENT, True))

    def test_duplicates_and_weak_passwords_are_rejected(self):
        cases = {
            'email': {'email': 'STUDENT1@test.test'},
            'student_id': {'student_id': 'T-1'},
            'password': {'password': 'short1'},
        }
        for field, change in cases.items():
            response = self.register(**change)
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.data['errors'])


class LoginTests(DormAssistTestCase):
    def login(self, email='student1@test.test', password=PASSWORD):
        return self.client.post('/api/auth/login/', {'email': email, 'password': password})

    def refresh(self, token):
        return self.client.post('/api/auth/refresh/', {'refresh': token})

    def test_login_returns_working_tokens(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        profile = self.client.get('/api/auth/profile/')
        self.assertEqual(profile.data['email'], 'student1@test.test')
        self.assertNotIn('password', profile.data)

    def test_invalid_credentials(self):
        self.assertEqual(self.login(password='wrong-password').status_code, 401)
        self.assertEqual(self.login(email='nobody@test.test').status_code, 401)

    def test_malformed_input_is_rejected_cleanly(self):
        for body in ([], {}, {'email': 5}, {'email': ['a'], 'password': {}}):
            self.assertEqual(self.client.post('/api/auth/login/', body).status_code, 400, body)
        client = self.as_user(self.student)
        self.assertEqual(client.post('/api/auth/logout/', []).status_code, 400)
        self.assertEqual(client.post('/api/requests/', []).status_code, 400)
        self.assertEqual(client.get('/api/requests/abc/').status_code, 404)
        self.assertEqual(client.get('/api/attachments/abc/').status_code, 404)

    def test_login_attempts_are_rate_limited(self):
        codes = [self.login(email='nobody@test.test').status_code for _ in range(21)]
        self.assertEqual(codes[-1], 429)

    def test_protected_endpoints_require_a_token(self):
        for path in ('requests', 'users', 'work-orders', 'buildings', 'preventive', 'dashboard/admin'):
            self.assertEqual(self.client.get(f'/api/{path}/').status_code, 401, path)

    def test_logout_revokes_the_refresh_token(self):
        tokens = self.login().data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.post('/api/auth/logout/', {'refresh': tokens['refresh']}).status_code, 204)
        self.client.credentials()
        self.assertEqual(self.refresh(tokens['refresh']).status_code, 401)

    def test_refresh_token_can_only_be_used_once(self):
        token = self.login().data['refresh']
        self.assertEqual(self.refresh(token).status_code, 200)
        self.assertEqual(self.refresh(token).status_code, 401)

    def test_suspended_user_loses_access_immediately(self):
        tokens = self.login().data
        url = f'/api/users/{self.student.pk}/'
        self.as_user(self.admin).patch(url, {'is_active': False})
        self.sign_out()
        self.assertEqual(self.login().status_code, 403)
        self.assertEqual(self.refresh(tokens['refresh']).status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get('/api/requests/').status_code, 401)
        self.client.credentials()
        self.as_user(self.admin).patch(url, {'is_active': True})
        self.sign_out()
        self.assertEqual(self.login().status_code, 200)

    def test_change_password(self):
        token = self.login().data['refresh']
        client = self.as_user(self.student)
        url = '/api/auth/change-password/'
        wrong = client.post(url, {'current_password': 'x', 'new_password': 'Another-Pass-7'})
        self.assertEqual(wrong.status_code, 400)
        right = client.post(url, {'current_password': PASSWORD, 'new_password': 'Another-Pass-7'})
        self.assertEqual(right.status_code, 200)
        self.sign_out()
        self.assertEqual(self.refresh(token).status_code, 401)
        self.assertEqual(self.login(password='Another-Pass-7').status_code, 200)


class UserManagementTests(DormAssistTestCase):
    def test_only_administrators_manage_users(self):
        for user in (self.student, self.technician):
            self.assertEqual(self.as_user(user).get('/api/users/').status_code, 403)
        self.assertEqual(self.as_user(self.admin).get('/api/users/').status_code, 200)

    def test_administrator_creates_technician_but_not_administrator(self):
        data = {'full_name': 'New Tech', 'email': 'nt@test.test', 'role': 'technician', 'password': PASSWORD}
        client = self.as_user(self.admin)
        self.assertEqual(client.post('/api/users/', data).status_code, 201)
        data.update(role='administrator', email='na@test.test')
        self.assertEqual(client.post('/api/users/', data).status_code, 400)

    def test_role_cannot_change_and_administrators_are_protected(self):
        client = self.as_user(self.admin)
        self.assertEqual(client.patch(f'/api/users/{self.student.pk}/', {'role': 'technician'}).status_code, 400)
        self.assertEqual(client.patch(f'/api/users/{self.admin.pk}/', {'is_active': False}).status_code, 403)
        self.assertEqual(client.delete(f'/api/users/{self.admin.pk}/').status_code, 403)

    def test_user_with_history_cannot_be_deleted(self):
        self.submit()
        client = self.as_user(self.admin)
        self.assertEqual(client.delete(f'/api/users/{self.student.pk}/').status_code, 409)
        self.assertEqual(client.delete(f'/api/users/{self.other_student.pk}/').status_code, 204)

    def test_profile_update_ignores_protected_fields(self):
        response = self.as_user(self.student).patch('/api/auth/profile/', {
            'full_name': 'Sam Renamed', 'room_id': self.room.pk, 'role': 'administrator', 'email': 'x@test.test',
        })
        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(
            (self.student.full_name, self.student.room_id, self.student.role, self.student.email),
            ('Sam Renamed', self.room.pk, 'student', 'student1@test.test'),
        )
