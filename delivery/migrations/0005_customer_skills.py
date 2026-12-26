from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('delivery', '0004_alter_savedjob_unique_together_alter_savedjob_job_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='customer',
            name='skills',
            field=models.CharField(blank=True, default='', max_length=300),
        ),
    ]
