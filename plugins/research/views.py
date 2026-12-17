"""
Views for the research plugin
"""
from collections import defaultdict
import csv
import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView, View
from django.utils.functional import cached_property
from django.http import HttpResponse, HttpResponseNotFound
from opal.models import Patient

from plugins.research import constants, models
from plugins.research.studies import get_study_class
from plugins.research.episode_categories import ResearchEpisode


class ResearchHomeView(LoginRequiredMixin, TemplateView):
    """
    The root page for this module
    """
    template_name = 'research/home.html'

    def get_context_data(self, *args, **kwargs):
        """
        Prepare data for the Research module overviwe.
        """
        context = super().get_context_data(*args, **kwargs)

        context['study_count']       = models.Study.objects.filter(archived=False).count()
        context['participant_count'] = models.StudyParticipant.objects.filter(
            study__archived=False).count()

        return context


class AbstractStudyDetailTemplateView(LoginRequiredMixin, TemplateView):
    """
    Parent class to prevent users without permissions URL guessing
    access to studies.
    """
    @cached_property
    def study(self):
        """
        Return the study our GET args point to.
        """
        return models.Study.objects.get(id=self.request.GET['study_id'])

    def get(self, *args, **kwargs):
        if self.study.visible_to_user(self.request.user):
            return super().get(*args, **kwargs)
        return HttpResponseNotFound()



class StudyListView(LoginRequiredMixin, TemplateView):
    """
    List view for research studies
    """
    template_name = 'research/study_list.html'

    def get_context_data(self, *args, **kwargs):
        """
        Prepare data for the study list page
        """
        context = super().get_context_data(*args, **kwargs)

        studies = [
            s for s in models.Study.objects.filter(archived=False)
            if s.visible_to_user(self.request.user)
        ]

        context['studies'] = studies

        return context


class StudyDetailView(AbstractStudyDetailTemplateView):
    """
    Detail view for a single study
    """

    _template_name = 'research/study_detail.html'

    @property
    def template_name(self, *args, **kwargs):
        return self.get_template_name()

    def get_template_name(self, *args, **kwargs):
        """
        Check to see if it is overriden
        """
        study = models.Study.objects.get(id=self.request.GET['study_id'])
        customisables = get_study_class(study.name)
        if customisables.template_name:
            return customisables.template_name
        return self._template_name

    def get_sex_breakdown(self, patients):
        """
        Given a list of PATIENTs, return a breakdown of their sex
        """
        by_sex = defaultdict(int)
        for patient in patients:
            demographics = patient.demographics()
            if demographics.sex:
                by_sex[demographics.sex] += 1
            else:
                by_sex['Not Known'] += 1

        return by_sex

    def get_age_groups(self, patients):
        """
        Given a list of PATIENTS, return a breakdown of their
        ages suitable for display as a bar chart
        """
        groups = ["0-20", "21-40", "41-60", "61-80", ">80"]

        children = 0
        twenties = 0
        fourties = 0
        sixties = 0
        old = 0

        for patient in patients:
            age = patient.demographics().age

            if not age:
                continue

            if age < 21:
                children += 1
                continue

            if age < 41:
                twenties += 1
                continue

            if age < 61:
                fourties += 1
                continue

            if age < 81:
                sixties += 1
                continue

            if age > 80:
                old += 1

        count = [children, twenties, fourties, sixties, old]

        return {
            "x_axis": json.dumps(groups),
            "vals"  : json.dumps(
                [
                    ["count"] + count
                ]
            )
        }

    def get_context_data(self, *args, **kwargs):
        """
        Prepare data for the study detail page
        """
        context = super().get_context_data(*args, **kwargs)

        study        = self.study

        participants = study.get_participants()
        patients     = [p.patient for p in participants]

        context['study'] = study
        context['participant_count'] = models.StudyParticipant.objects.filter(study=study).count()

        context['sexes']    = self.get_sex_breakdown(patients)
        context['age_groups'] = self.get_age_groups(patients)

        customisables = get_study_class(study.name)
        for k, v in customisables.get_context_data().items():
            context[k] = v

        return context


class StudyPatientDetailView(AbstractStudyDetailTemplateView):
    """
    Detail view for a single study
    """

    template_name = 'research/study_patient_detail.html'

    @cached_property
    def participant(self):
        """
        Return the participant our GET args point to.
        """
        return models.StudyParticipant.objects.get(id=self.request.GET['participant_id'])

    def get_context_data(self, *args, **kwargs):
        """
        Prepare data for the study detail page
        """
        context = super().get_context_data(*args, **kwargs)

        patient = self.participant.patient
        episode, _ = patient.episode_set.get_or_create(category_name=ResearchEpisode.display_name)

        context['study'] = self.study
        context['participant'] = self.participant
        context['episode'] = episode

        context ['notes'] = models.ResearchNote.objects.filter(study=self.study, episode=episode)

        return context



class StudyAddParticipantsView(AbstractStudyDetailTemplateView):
    """
    Detail view to add participants
    """
    template_name = 'research/study_add_participants.html'

    def get_context_data(self, *args, **kwargs):
        """
        Fetch study context
        """
        context = super().get_context_data(*args, **kwargs)

        study = self.study

        context['study'] = study
        context['participant_count'] = models.StudyParticipant.objects.filter(study=study).count()

        return context


class StudyParticipantListView(AbstractStudyDetailTemplateView):
    """
    Detail view for study participants
    """
    template_name = "research/study_participant_list.html"

    def get_context_data(self, *args, **kwargs):
        """
        Fetch study context
        """
        context = super().get_context_data(*args, **kwargs)
        context['user_is_academic'] = 'academic' in self.request.user.profile.get_roles()['default']

        study = self.study

        removed = study.get_removed_participants()

        context['study'] = study
        context['participant_count'] = models.StudyParticipant.objects.filter(study=study).count()
        context['nonparticipants']     = removed
        context['has_nonparticipants'] = len(removed) > 0

        return context


class StudyDownloadView(LoginRequiredMixin, View):
    """
    Download data for a study
    """
    def get(self, *args, **kwargs):
        """
        Build and return a study CSV
        """
        study = models.Study.objects.get(id=kwargs['study_id'])

        if not study.visible_to_user(self.request.user):
            return HttpResponseNotFound()

        customisables = get_study_class(study.name)

        response = customisables.download(study)

        return response


class StudySamplesView(AbstractStudyDetailTemplateView):
    """
    Show matched samples for this study from our lab feed
    """
    template_name = 'research/study_samples.html'

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)

        order = 'trigger_test__observation_datetime'
        order_text = 'Newest First'
        order_params = '?reverse=True'


        if 'reverse' in self.request.GET:
            order_text = 'Oldest First'
            order_params = ''
            order = '-'+order

        context ['order_text'] = order_text
        context ['order_params'] = order_params

        context['study'] = self.study

        samples = models.AMRBenchTestMeta.objects.all().order_by(order)

        if 'organism' in self.request.GET:
            samples = samples.filter(trigger_test__organism=self.request.GET['organism'])

        context['samples'] = samples

        context['sample_count'] = models.AMRBenchTestMeta.objects.all().count()

        context['organisms'] = constants.AMRBENCH_ORGANISMS

        return context
