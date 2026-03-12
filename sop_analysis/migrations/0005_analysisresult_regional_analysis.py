# Generated migration for adding regional_analysis field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sop_analysis', '0004_phrasecategory_resourcecategory_phraseslibrary_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='analysisresult',
            name='regional_analysis',
            field=models.JSONField(blank=True, default=dict, null=True),
        ),
    ]