from django.db import models


class Article(models.Model):
    source_url = models.URLField(unique=True, db_index=True)
    source_domain = models.CharField(max_length=255, db_index=True)

    title = models.CharField(max_length=500)
    html_content = models.TextField()
    text_content = models.TextField()

    # storing TZ-aware datetime in UTC
    published_at = models.DateTimeField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-published_at", "-id"]

    def __str__(self):
        return f"{self.title} ({self.source_domain})"
