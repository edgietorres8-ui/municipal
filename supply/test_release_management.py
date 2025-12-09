from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch
from .models import UserProfile, SupplyItem, SupplyRequest, InventoryTransaction, SupplyCategory
from .forms import ReleaseFilterForm, ReleaseConfirmationForm, BulkReleaseForm, ReleaseHistoryFilterForm


class ReleaseManagementViewsTestCase(TestCase):
    """Test cases for release management views"""
    
    def setUp(self):
        # Create test users
        self.gso_user = User.objects.create_user(
            username='gso_user_release',
            password='testpass123',
            email='gso@test.com',
            first_name='GSO',
            last_name='Staff'
        )
        profile, created = UserProfile.objects.get_or_create(
            user=self.gso_user,
            defaults={
                'role': 'GSO',
                'department': 'General Services Office'
            }
        )
        if not created:
            profile.role = 'GSO'
            profile.department = 'General Services Office'
            profile.save()

        self.dept_user = User.objects.create_user(
            username='dept_user_release',
            password='testpass123',
            email='dept@test.com',
            first_name='Department',
            last_name='User'
        )
        profile, created = UserProfile.objects.get_or_create(
            user=self.dept_user,
            defaults={
                'role': 'DEPARTMENT',
                'department': 'IT Department'
            }
        )
        if not created:
            profile.role = 'DEPARTMENT'
            profile.department = 'IT Department'
            profile.save()
        
        # Create test category and supply item
        self.category = SupplyCategory.objects.create(
            name='Office Supplies',
            description='General office supplies'
        )
        
        self.supply_item = SupplyItem.objects.create(
            name='Test Item',
            description='Test item for release',
            unit='pieces',
            current_stock=100,
            minimum_stock=10,
            category=self.category
        )
        
        # Create test requests
        self.approved_request = SupplyRequest.objects.create(
            requester=self.dept_user,
            department='IT Department',
            item=self.supply_item,
            quantity=10,
            purpose='Testing release functionality',
            status='APPROVED',
            approved_by=self.gso_user,
            approved_at=timezone.now()
        )
        
        self.released_request = SupplyRequest.objects.create(
            requester=self.dept_user,
            department='IT Department',
            item=self.supply_item,
            quantity=5,
            purpose='Already released request',
            status='RELEASED',
            approved_by=self.gso_user,
            approved_at=timezone.now(),
            released_by=self.gso_user,
            released_at=timezone.now(),
            release_remarks='Test release'
        )
        
        self.client = Client()

    def test_release_management_view_access(self):
        """Test that only GSO users can access release management"""
        # Test unauthenticated access
        response = self.client.get(reverse('supply:release_management'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
        
        # Test department user access
        self.client.login(username='dept_user_release', password='testpass123')
        response = self.client.get(reverse('supply:release_management'))
        self.assertEqual(response.status_code, 302)  # Redirect due to role restriction

        # Test GSO user access
        self.client.login(username='gso_user_release', password='testpass123')
        response = self.client.get(reverse('supply:release_management'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Release Management')

    def test_release_management_view_content(self):
        """Test release management view displays correct content"""
        self.client.login(username='gso_user_release', password='testpass123')
        response = self.client.get(reverse('supply:release_management'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Release Management')
        self.assertContains(response, self.approved_request.request_id)
        self.assertNotContains(response, self.released_request.request_id)  # Should not show released requests
        
        # Check statistics
        self.assertIn('total_approved', response.context)
        self.assertIn('ready_for_release', response.context)
        self.assertIn('partial_release_available', response.context)

    def test_release_management_filtering(self):
        """Test filtering functionality in release management"""
        self.client.login(username='gso_user_release', password='testpass123')
        
        # Test department filter
        response = self.client.get(reverse('supply:release_management'), {
            'department': 'IT Department'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.approved_request.request_id)
        
        # Test search filter
        response = self.client.get(reverse('supply:release_management'), {
            'search': self.approved_request.request_id
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.approved_request.request_id)

    def test_individual_release_request(self):
        """Test individual request release functionality"""
        self.client.login(username='gso_user_release', password='testpass123')
        
        # Test GET request (view release details)
        response = self.client.get(reverse('supply:release_request', args=[self.approved_request.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.approved_request.request_id)
        
        # Test POST request (release the request)
        initial_stock = self.supply_item.current_stock
        response = self.client.post(reverse('supply:release_request', args=[self.approved_request.id]), {
            'release_remarks': 'Test release notes',
            'confirm_release': True
        })
        
        # Check that request was released
        self.approved_request.refresh_from_db()
        self.assertEqual(self.approved_request.status, 'RELEASED')
        self.assertEqual(self.approved_request.released_by, self.gso_user)
        self.assertIsNotNone(self.approved_request.released_at)
        self.assertEqual(self.approved_request.release_remarks, 'Test release notes')
        
        # Check inventory was updated
        self.supply_item.refresh_from_db()
        self.assertEqual(self.supply_item.current_stock, initial_stock - self.approved_request.quantity)
        
        # Check inventory transaction was created
        transaction = InventoryTransaction.objects.filter(
            reference_request=self.approved_request,
            transaction_type='OUT'
        ).first()
        self.assertIsNotNone(transaction)
        self.assertEqual(transaction.quantity, self.approved_request.quantity)
        self.assertEqual(transaction.performed_by, self.gso_user)

    @patch('supply.views._send_release_notification')
    def test_release_notification_sent(self, mock_notification):
        """Test that release notification is sent"""
        self.client.login(username='gso_user_release', password='testpass123')

        response = self.client.post(reverse('supply:release_request', args=[self.approved_request.id]), {
            'release_remarks': 'Test release with notification',
            'confirm_release': True
        })
        
        # Verify notification function was called
        mock_notification.assert_called_once_with(self.approved_request)

    def test_release_insufficient_stock(self):
        """Test release behavior with insufficient stock"""
        # Create request with quantity exceeding stock
        insufficient_request = SupplyRequest.objects.create(
            requester=self.dept_user,
            department='IT Department',
            item=self.supply_item,
            quantity=200,  # More than current stock (100)
            purpose='Testing insufficient stock',
            status='APPROVED',
            approved_by=self.gso_user,
            approved_at=timezone.now()
        )
        
        self.client.login(username='gso_user_release', password='testpass123')

        # Attempt to release
        response = self.client.post(reverse('supply:release_request', args=[insufficient_request.id]), {
            'release_remarks': 'Should fail',
            'confirm_release': True
        })
        
        # Request should not be released
        insufficient_request.refresh_from_db()
        self.assertNotEqual(insufficient_request.status, 'RELEASED')

    def test_bulk_release_operations(self):
        """Test bulk release functionality"""
        # Create additional approved request
        request2 = SupplyRequest.objects.create(
            requester=self.dept_user,
            department='IT Department',
            item=self.supply_item,
            quantity=5,
            purpose='Second test request',
            status='APPROVED',
            approved_by=self.gso_user,
            approved_at=timezone.now()
        )
        
        self.client.login(username='gso_user_release', password='testpass123')

        initial_stock = self.supply_item.current_stock
        
        # Perform bulk release
        response = self.client.post(reverse('supply:bulk_release_operations'), {
            'selected_requests': f'{self.approved_request.id},{request2.id}',
            'release_remarks': 'Bulk release test',
            'allow_partial_release': False
        })
        
        # Check both requests were released
        self.approved_request.refresh_from_db()
        request2.refresh_from_db()
        
        self.assertEqual(self.approved_request.status, 'RELEASED')
        self.assertEqual(request2.status, 'RELEASED')
        
        # Check inventory was updated correctly
        self.supply_item.refresh_from_db()
        expected_stock = initial_stock - self.approved_request.quantity - request2.quantity
        self.assertEqual(self.supply_item.current_stock, expected_stock)

    def test_release_history_view(self):
        """Test release history view"""
        self.client.login(username='gso_user_release', password='testpass123')
        
        response = self.client.get(reverse('supply:release_history'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Release History')
        self.assertContains(response, self.released_request.request_id)
        
        # Check statistics
        self.assertIn('total_released', response.context)
        self.assertIn('today_released', response.context)
        self.assertIn('this_week_released', response.context)

    def test_release_history_filtering(self):
        """Test release history filtering"""
        self.client.login(username='gso_user_release', password='testpass123')
        
        # Test department filter
        response = self.client.get(reverse('supply:release_history'), {
            'department': 'IT Department'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.released_request.request_id)
        
        # Test released_by filter
        response = self.client.get(reverse('supply:release_history'), {
            'released_by': self.gso_user.get_full_name()
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.released_request.request_id)

    def test_release_detail_view(self):
        """Test release detail view for released requests"""
        self.client.login(username='gso_user_release', password='testpass123')
        
        response = self.client.get(reverse('supply:release_detail_view', args=[self.released_request.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.released_request.request_id)
        self.assertContains(response, 'Test release')  # Release remarks


class ReleaseFormsTestCase(TestCase):
    """Test cases for release management forms"""
    
    def test_release_filter_form(self):
        """Test ReleaseFilterForm validation and functionality"""
        form_data = {
            'department': 'IT Department',
            'search': 'test search',
            'date_from': '2024-01-01',
            'date_to': '2024-12-31',
            'sort_by': '-approved_at'
        }
        form = ReleaseFilterForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_release_confirmation_form(self):
        """Test ReleaseConfirmationForm validation"""
        form_data = {
            'release_remarks': 'Test release notes',
            'confirm_release': True
        }
        form = ReleaseConfirmationForm(data=form_data)
        self.assertTrue(form.is_valid())
        
        # Test without confirmation
        form_data['confirm_release'] = False
        form = ReleaseConfirmationForm(data=form_data)
        self.assertFalse(form.is_valid())

    def test_bulk_release_form(self):
        """Test BulkReleaseForm validation"""
        form_data = {
            'selected_requests': '1,2,3',
            'release_remarks': 'Bulk release notes',
            'allow_partial_release': True
        }
        form = BulkReleaseForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_release_history_filter_form(self):
        """Test ReleaseHistoryFilterForm validation"""
        form_data = {
            'department': 'IT Department',
            'search': 'test search',
            'date_from': '2024-01-01',
            'date_to': '2024-12-31',
            'released_by': 'GSO Staff',
            'sort_by': '-released_at'
        }
        form = ReleaseHistoryFilterForm(data=form_data)
        self.assertTrue(form.is_valid())


class ReleaseModelMethodsTestCase(TestCase):
    """Test cases for release-related model methods"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser_model', password='testpass123')
        self.category = SupplyCategory.objects.create(
            name='Test Category',
            description='Test category for models'
        )
        self.item = SupplyItem.objects.create(
            name='Test Item',
            unit='pieces',
            current_stock=50,
            minimum_stock=10,
            category=self.category
        )
        
        self.request = SupplyRequest.objects.create(
            requester=self.user,
            department='Test Department',
            item=self.item,
            quantity=20,
            purpose='Test purpose',
            status='APPROVED'
        )

    def test_can_be_released_method(self):
        """Test can_be_released method"""
        # Should be releasable with sufficient stock
        self.assertTrue(self.request.can_be_released())
        
        # Should not be releasable with insufficient stock
        self.request.quantity = 100  # More than current stock
        self.request.save()
        self.assertFalse(self.request.can_be_released())
        
        # Should not be releasable if not approved
        self.request.quantity = 20
        self.request.status = 'PENDING'
        self.request.save()
        self.assertFalse(self.request.can_be_released())

    def test_release_method(self):
        """Test release method"""
        initial_stock = self.item.current_stock
        
        # Release the request
        result = self.request.release(self.user, "Test release")
        
        self.assertTrue(result)
        self.request.refresh_from_db()
        
        # Check request status
        self.assertEqual(self.request.status, 'RELEASED')
        self.assertEqual(self.request.released_by, self.user)
        self.assertIsNotNone(self.request.released_at)
        self.assertEqual(self.request.release_remarks, "Test release")
        
        # Check inventory update
        self.item.refresh_from_db()
        self.assertEqual(self.item.current_stock, initial_stock - self.request.quantity)
        
        # Check inventory transaction
        transaction = InventoryTransaction.objects.filter(
            reference_request=self.request,
            transaction_type='OUT'
        ).first()
        self.assertIsNotNone(transaction)

    def test_release_with_tracking_method(self):
        """Test release_with_tracking method"""
        result = self.request.release_with_tracking(self.user, "Tracked release")

        self.assertTrue(result['success'], f"Release failed: {result.get('message', 'No message')}")
        self.assertIn('Successfully released', result['message'])
        self.assertIn('details', result)
        self.assertIn('released_items', result['details'])
        self.assertIn('released_at', result['details'])
        self.assertIn('released_by', result['details'])

    def test_get_release_progress_method(self):
        """Test get_release_progress method"""
        # Before release
        progress = self.request.get_release_progress()
        self.assertFalse(progress['is_released'])
        self.assertEqual(progress['progress_percentage'], 0)
        
        # After release
        self.request.release(self.user, "Progress test")
        progress = self.request.get_release_progress()
        self.assertTrue(progress['is_released'])
        self.assertEqual(progress['progress_percentage'], 100)
