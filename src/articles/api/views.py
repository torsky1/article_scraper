from rest_framework import generics
from articles.models import Article
from .serializers import ArticleSerializer


class ArticleListView(generics.ListAPIView):
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        source = self.request.query_params.get("source")
        if source:
            # allow passing domain like 'galicjaexpress.pl' or 'https://galicjaexpress.pl'
            domain = source.replace("https://", "").replace("http://", "").split("/")[0]
            qs = qs.filter(source_domain__icontains=domain)
        return qs


class ArticleDetailView(generics.RetrieveAPIView):
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer
