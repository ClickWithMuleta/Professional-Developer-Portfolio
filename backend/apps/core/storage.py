"""
Cloudinary Media Storage Backend for Django 5.1+
================================================
Uses the official `cloudinary` Python SDK and Django's modern `STORAGES` API
to persist uploaded media files (`Profile.avatar`, `Profile.resume`,
`Project.featured_image`) outside Render's ephemeral filesystem.

Key design guarantees:
  - Zero runtime interference with WhiteNoise static files (`STORAGES['staticfiles']`).
  - Automatic `resource_type` routing:
      * Images (.png, .jpg, .webp, .svg, etc.) -> resource_type='image' with f_auto,q_auto
      * Videos (.mp4, .webm, etc.)             -> resource_type='video'
      * Documents/other (.pdf, .zip, etc.)     -> resource_type='raw'
  - Deterministic local URL generation (no per-row Cloudinary API calls on list endpoints).
  - Windows & POSIX safe path normalization.
"""

import logging
import mimetypes
import os
import urllib.request

import cloudinary
import cloudinary.api
import cloudinary.exceptions
import cloudinary.uploader
from cloudinary.utils import cloudinary_url
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = frozenset({
    '.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.avif', '.bmp', '.ico', '.tiff',
})
VIDEO_EXTENSIONS = frozenset({
    '.mp4', '.webm', '.mov', '.avi', '.mkv', '.m4v',
})


@deconstructible
class CloudinaryMediaStorage(Storage):
    """
    Custom Django Storage backend backed by Cloudinary CDN.
    Configured via `STORAGES['default']` in Django settings.
    """

    def __init__(self, folder=None):
        self.folder = (
            folder
            if folder is not None
            else getattr(settings, 'CLOUDINARY_MEDIA_FOLDER', 'muleta_portfolio')
        ).strip('/')

    def _ensure_configured(self):
        cfg = cloudinary.config()
        if not (cfg.cloud_name and cfg.api_key and cfg.api_secret):
            raise ImproperlyConfigured(
                'Cloudinary credentials are not configured. Set CLOUDINARY_URL or '
                'CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, and CLOUDINARY_API_SECRET.'
            )

    @staticmethod
    def _normalize_name(name: str) -> str:
        return name.replace('\\', '/').lstrip('/')

    @staticmethod
    def _get_resource_type(name: str) -> str:
        _, ext = os.path.splitext(name.lower())
        if ext in IMAGE_EXTENSIONS:
            return 'image'
        if ext in VIDEO_EXTENSIONS:
            return 'video'
        # Fallback to mimetypes if extension is missing or ambiguous
        mime_type, _ = mimetypes.guess_type(name)
        if mime_type:
            if mime_type.startswith('image/'):
                return 'image'
            if mime_type.startswith('video/'):
                return 'video'
        return 'raw'

    def _full_public_id(self, name: str, resource_type: str) -> str:
        clean = self._normalize_name(name)
        if self.folder and not clean.startswith(f'{self.folder}/'):
            prefixed = f'{self.folder}/{clean}'
        else:
            prefixed = clean

        # Cloudinary strips extensions from image/video public_ids, but keeps them for raw files
        if resource_type in ('image', 'video'):
            stem, _ = os.path.splitext(prefixed)
            return stem
        return prefixed

    def _relative_name_from_public_id(self, public_id: str, fmt: str, resource_type: str) -> str:
        rel = public_id
        if self.folder and rel.startswith(f'{self.folder}/'):
            rel = rel[len(self.folder) + 1:]

        if resource_type in ('image', 'video') and fmt:
            return f'{rel}.{fmt}'
        return rel

    def _save(self, name, content):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        resource_type = self._get_resource_type(clean_name)
        public_id = self._full_public_id(clean_name, resource_type)

        # Pillow or validators may have moved the file pointer prior to save()
        if hasattr(content, 'seek'):
            content.seek(0)

        result = cloudinary.uploader.upload(
            content,
            public_id=public_id,
            resource_type=resource_type,
            overwrite=True,
            invalidate=True,
            unique_filename=False,
        )

        stored_name = self._relative_name_from_public_id(
            result.get('public_id', public_id),
            result.get('format', ''),
            resource_type,
        )
        logger.info(
            'Uploaded media asset "%s" to Cloudinary (%s).',
            stored_name,
            resource_type,
        )
        return stored_name

    def _open(self, name, mode='rb'):
        url = self.url(name)
        with urllib.request.urlopen(url, timeout=15) as response:
            return ContentFile(response.read(), name=self._normalize_name(name))

    def exists(self, name):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        resource_type = self._get_resource_type(clean_name)
        public_id = self._full_public_id(clean_name, resource_type)

        try:
            cloudinary.api.resource(public_id, resource_type=resource_type)
            return True
        except cloudinary.exceptions.NotFound:
            return False
        except Exception as exc:
            logger.warning('Cloudinary exists() check failed for "%s": %s', clean_name, exc)
            return False

    def delete(self, name):
        if not name:
            return
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        resource_type = self._get_resource_type(clean_name)
        public_id = self._full_public_id(clean_name, resource_type)

        try:
            cloudinary.uploader.destroy(
                public_id,
                resource_type=resource_type,
                invalidate=True,
            )
            logger.info('Deleted media asset "%s" from Cloudinary.', clean_name)
        except Exception as exc:
            logger.warning('Failed to delete Cloudinary asset "%s": %s', clean_name, exc)

    def size(self, name):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        resource_type = self._get_resource_type(clean_name)
        public_id = self._full_public_id(clean_name, resource_type)

        try:
            info = cloudinary.api.resource(public_id, resource_type=resource_type)
            return int(info.get('bytes', 0))
        except Exception:
            return 0

    def url(self, name):
        if not name:
            return ''
        clean_name = self._normalize_name(name)
        if clean_name.startswith(('http://', 'https://')):
            return clean_name

        resource_type = self._get_resource_type(clean_name)
        public_id = self._full_public_id(clean_name, resource_type)
        _, ext = os.path.splitext(clean_name)
        ext_no_dot = ext.lstrip('.').lower()

        options = {
            'resource_type': resource_type,
            'force_version': False,
            'secure': True,
        }

        if resource_type == 'image':
            if ext_no_dot:
                options['format'] = ext_no_dot
            if ext_no_dot != 'svg':
                options['fetch_format'] = 'auto'
                options['quality'] = 'auto'
        elif resource_type == 'video' and ext_no_dot:
            options['format'] = ext_no_dot

        generated_url, _ = cloudinary_url(public_id, **options)
        return generated_url
