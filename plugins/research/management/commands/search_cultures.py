"""
Management command to fill ResearchTriggerTest instances
"""
import datetime

from django.core.management.base import BaseCommand

from plugins.labtests.models import Observation

from plugins.research import models

STUDY_ID = 12

search_strings = [
    'Escherichia coli',
    'Enterococcus faecium',
    'Pseudomonas aeruginosa',
    'Enterobacter cloacae',
    'Acinetobacter baumannii',
    'Klebsiella pneumoniae',
]


class Command(BaseCommand):
    def handle(self, *args, **options):
        start = datetime.date(2026, 9, 1)

        print('filtering observations')
        obs = Observation.objects.filter(
            test__test_name='BLOOD CULTURE',
            observation_name='Blood Isolate(s)',
            test__datetime_ordered__gte=start
        )

        print('fetching study test/patient ids')
        study        = models.Study.objects.get(id=STUDY_ID)
        participants = study.get_participants()
        patient_ids  = [part.patient_id for part in participants]
        lab_numbers  = [tt.lab_number for tt in models.ResearchTriggerTest.objects.all()]

        for observation in obs:
            if observation.test.patient_id not in patient_ids:
                continue # Culture not in our cohort, ignore this.

            if observation.test.lab_number in lab_numbers:
                continue # Culture already registered with study, ignore this

            for term in search_strings:
                if term in observation.observation_value:
                    tt         = ResearchTriggerTest()
                    tt.patient    = observation.test.patient
                    tt.lab_number = observation.test.lab_number
                    tt.observation_datetime = observation.test.datetime_ordered
                    tt.reported_datetime = observation.reported_datetime
                    tt.value = observation.observation_value
                    tt.organism = term
                    tt.save()
                    count = ResearchTriggerTest.objects.all().count()
                    print(f"Saved {count}")



#            print(f"{observation.test.lab_number} {observation.test.patient.demographics().hospital_number} {observation.test.datetime_ordered} {observation.observation_value}")


            # if 'Escherichia coli' in observation.observation_value:
            #     value = observation.observation_value
            #     if '~Antibiogram~' in value:
            #         value = value.split('~Antibiogram~')[0]

            #     print(f"{observation.test.lab_number} {observation.test.patient.demographics().hospital_number} {observation.test.datetime_ordered} {value}")
            #     print('-')
