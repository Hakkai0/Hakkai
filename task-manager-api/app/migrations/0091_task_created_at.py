from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0090_task_due_date'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True),
        ),
    ]