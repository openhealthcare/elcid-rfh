angular.module('opal.controllers').controller('EditAMRSampleCtrl', function(
    $scope, $window, $http, $q, ngProgressLite, $modalInstance, sample_id, sample_data
){
    "use strict";

    var url = '/api/v0.1/amrtestmeta/'+sample_id+'/';

    $scope.editing = {
        sample: sample_data
    };

    $scope.save = function(){
        ngProgressLite.set(0);
        ngProgressLite.start();

        $http.put(url,
                   {
                       data: $scope.editing.sample
                   }
                  ).then(
            function(response){
                ngProgressLite.done();
                $window.location.reload();
            },
            function(){
                ngProgressLite.done();
                $modalInstance.close('Error');
                $window.alert('Error: Could not edit note');
            }

        );

    }

    $scope.cancel = function(){
        $modalInstance.close('Cancel');
    }

});
