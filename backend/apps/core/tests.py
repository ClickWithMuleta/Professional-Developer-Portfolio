"""
Core App Tests — Cloudinary Media Storage & Health Probe
========================================================
Verifies:
  1. CloudinaryMediaStorage path normalization, resource_type routing, URL generation,
     save/exists/delete/size behavior (with mocked Cloudinary network calls).
  2. Fail-fast ImproperlyConfigured error when credentials are missing.
  3. Health check endpoint response structure.
"""

from unittest.mock import patch

import cloudinary
import cloudinary.exceptions
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.storage import CloudinaryMediaStorage


class CloudinaryMediaStorageTests(TestCase):
    """Unit tests for CloudinaryMediaStorage (no live network calls)."""

    def setUp(self):
        super().setUp()
        cloudinary.config(
            cloud_name='test-cloud',
            api_key='test-key',
            api_secret='test-secret',
            secure=True,
        )
        self.storage = CloudinaryMediaStorage(folder='muleta_portfolio')

    def test_url_generation_for_raster_image_applies_auto_optimization(self):
        url = self.storage.url('projects\\moibirr_dashbord.png')
        self.assertEqual(
            url,
            'https://res.cloudinary.com/test-cloud/image/upload/f_auto,q_auto/muleta_portfolio/projects/moibirr_dashbord.png',
        )

    def test_url_generation_for_svg_skips_auto_transform(self):
        url = self.storage.url('projects/diagram.svg')
        self.assertEqual(
            url,
            'https://res.cloudinary.com/test-cloud/image/upload/muleta_portfolio/projects/diagram.svg',
        )

    def test_url_generation_for_pdf_uses_raw_resource_type(self):
        url = self.storage.url('resumes/Muleta_Sisay_Resume.pdf')
        self.assertEqual(
            url,
            'https://res.cloudinary.com/test-cloud/raw/upload/muleta_portfolio/resumes/Muleta_Sisay_Resume.pdf',
        )

    @patch('apps.core.storage.cloudinary.uploader.upload')
    def test_save_image_seeks_content_and_returns_relative_name(self, mock_upload):
        mock_upload.return_value = {
            'public_id': 'muleta_portfolio/profile/mule',
            'format': 'jpg',
        }
        file_obj = ContentFile(b'fake-image-bytes', name='mule.jpg')
        # Simulate Pillow leaving file pointer at EOF before Django saves
        file_obj.read()

        stored_name = self.storage._save('profile\\mule.jpg', file_obj)

        self.assertEqual(stored_name, 'profile/mule.jpg')
        mock_upload.assert_called_once()
        _, kwargs = mock_upload.call_args
        self.assertEqual(kwargs['public_id'], 'muleta_portfolio/profile/mule')
        self.assertEqual(kwargs['resource_type'], 'image')
        self.assertEqual(file_obj.tell(), 0)

    @patch('apps.core.storage.cloudinary.uploader.upload')
    def test_save_pdf_uploads_as_raw_with_extension_preserved(self, mock_upload):
        mock_upload.return_value = {
            'public_id': 'muleta_portfolio/resumes/My_Resume.pdf',
        }
        file_obj = ContentFile(b'%PDF-1.4...', name='My_Resume.pdf')
        stored_name = self.storage._save('resumes/My_Resume.pdf', file_obj)

        self.assertEqual(stored_name, 'resumes/My_Resume.pdf')
        _, kwargs = mock_upload.call_args
        self.assertEqual(kwargs['public_id'], 'muleta_portfolio/resumes/My_Resume.pdf')
        self.assertEqual(kwargs['resource_type'], 'raw')

    @patch('apps.core.storage.cloudinary.api.resource')
    def test_exists_handles_found_and_not_found(self, mock_resource):
        mock_resource.return_value = {'public_id': 'muleta_portfolio/profile/mule'}
        self.assertTrue(self.storage.exists('profile/mule.jpg'))

        mock_resource.side_effect = cloudinary.exceptions.NotFound('Not found')
        self.assertFalse(self.storage.exists('profile/missing.jpg'))

    @patch('apps.core.storage.cloudinary.uploader.destroy')
    def test_delete_calls_cloudinary_destroy_with_correct_resource_type(self, mock_destroy):
        self.storage.delete('resumes/My_Resume.pdf')
        mock_destroy.assert_called_once_with(
            'muleta_portfolio/resumes/My_Resume.pdf',
            resource_type='raw',
            invalidate=True,
        )

    def test_missing_credentials_raises_improperly_configured(self):
        cloudinary.config(cloud_name='', api_key='', api_secret='')
        with self.assertRaises(ImproperlyConfigured):
            self.storage.exists('profile/mule.jpg')


class HealthCheckTests(APITestCase):
    """Verify production health-check endpoint."""

    def test_health_endpoint_returns_200(self):
        response = self.client.get('/api/v1/health/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['data']['status'], 'healthy')
        self.assertEqual(data['data']['database']['status'], 'connected')
