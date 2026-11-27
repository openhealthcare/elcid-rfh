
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

        with csv.read(open(sys.argv[-1], 'r')) as csvfile:
            for line in csvfile:

                for text in search_strings:
                    if text in line:
                        print(line)
