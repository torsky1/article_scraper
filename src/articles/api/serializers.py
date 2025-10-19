from rest_framework import serializers
from articles.models import Article


class ArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = [
            "id",
            "source_url",
            "source_domain",
            "title",
            "html_content",
            "text_content",
            "published_at",
            "created_at",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        dt = instance.published_at
        data["published_at"] = dt.strftime("%d.%m.%Y %H:%M:%S") if dt else None
        return data
