
import sys
import csv
from django.core.management.base import BaseCommand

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

        with open('/tmp/allcultures.csv', 'r') as fh:
            data = csv.reader(fh)

            for line in data:

                for text in search_strings:
                    if text in line:
                        print(line)
