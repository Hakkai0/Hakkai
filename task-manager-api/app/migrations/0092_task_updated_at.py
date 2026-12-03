from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0091_task_created_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='updated_at',
            field=models.DateTimeField(auto_now=True),
        ),
    ]