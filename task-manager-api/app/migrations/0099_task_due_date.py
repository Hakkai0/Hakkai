from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0098_task_priority'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='due_date',
            field=models.DateField(null=True, blank=True),
        ),
    ]