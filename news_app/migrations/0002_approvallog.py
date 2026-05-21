"""Add ApprovalLog model for persisting article approval events."""

import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    """Create the ApprovalLog table."""

    dependencies = [
        ('news_app', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ApprovalLog',
            fields=[
                (
                    'id',
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name='ID',
                    ),
                ),
                ('article_id', models.IntegerField()),
                (
                    'title',
                    models.CharField(max_length=255),
                ),
                (
                    'approved_at',
                    models.DateTimeField(
                        default=django.utils.timezone.now
                    ),
                ),
            ],
        ),
    ]
