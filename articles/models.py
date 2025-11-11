from django.db import models

class Article(models.Model):
    title = models.CharField(max_length=500)
    content = models.TextField(blank=True)
    url = models.URLField(unique=True)
    published_date = models.DateTimeField(null=True, blank=True, db_index=True)
    source = models.CharField(max_length=200, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-published_date", "-created_at"]

    def __str__(self):
        return self.title[:80]
