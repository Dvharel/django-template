from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status, viewsets, mixins
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny

from .models import Article
from .serializers import ArticleSerializer
from services.summarization_service import summarize_article, SummarizationError
from services.summarization_service import summarize_article, SummarizationError


class ArticleViewSet(mixins.ListModelMixin,
                     mixins.RetrieveModelMixin,
                     viewsets.GenericViewSet):
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer
    permission_classes = [AllowAny]

    @action(detail=True, methods=["get"])
    def summary(self, request, pk=None):
        # validate pk is an integer
        try:
            article_id = int(pk)
        except (TypeError, ValueError):
            raise NotFound("Invalid article id")

        try:
            summary = summarize_article(article_id)
            return Response({"id": article_id, "summary": summary})
        except SummarizationError as e:
            raise NotFound(str(e))
        except Exception:
            return Response({"error": "Unexpected error"}, status=status.HTTP_502_BAD_GATEWAY)
