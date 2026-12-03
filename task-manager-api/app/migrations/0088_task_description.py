from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0087_task_assigned_to'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='description',
            field=models.TextField(blank=True),
        ),
    ]