$(document).ready(function(){
	
	var staffHome = $('body').data('staff-home');
	var series = $('body').data('series');
	var seriesTotal = parseInt($('body').data('total'));
	
	/*Top Pastoral Staff*/
	
	$('#staff-list-2 article h4 a').each(function(){
		var $this = $(this);
		if( $(this).data('staff-slug') === 'jeff-little'){
			$this.attr("href", "/about/meet-pastor-jeff/");
		}
	});
	
	//no way for mobile to see contact button on the designs so here ya go
	$('html.touch-on body').on('click', '#staff-list-2 article .image', function(event) {
		$(this).addClass('on');
	});
	
	/*Btm All Staff*/
	
	//sorter
	$('.sorter').change(function(event){
		event.preventDefault();
		var data = 'home='+staffHome;
			data += '&group='+this.value;
		filterStaff('load', data);
		$('#module-search-term').val('');
	});
			
	//search
	$('#module-search').submit(function(e) {
		e.preventDefault();
		var keywords = $('#module-search-term', this).val().replace(/\s+/g, ' ');;
		if (keywords != '') {
			searchStaff(keywords.replace(/\s+/g, '+'));
			$('#select-group option:selected').removeAttr('selected');
			$('#select-group').val('').attr('selected', 'selected');
			if ($('#content .ui-selectmenu-button').length>0) {
				$('#select-group').selectmenu('refresh');
			 }
		}
	});
  
});

function filterStaff(type, data){
	$('#staff-list').addClass('loading');
	$.ajax({
		url : '/_components/ajax/ajax-staff-filter.php',
		type: 'GET',
		data: data,
		success:function(results) {
			if(type=='load'){
				$('#staff-list').html(results);
			}else if(type=='append'){
				$(results).appendTo('#staff-list');
			}
			$('#staff-list').removeClass('loading');
		},
		error: function(results, textStatus, jqXHR) {
			//add error messages as needed console.log(jqXHR.responseText);
		}
	});
}

function searchStaff(keywords){
	$('#staff-list').addClass('loading');
	$.ajax({
		url : '/_components/ajax/ajax-staff-search.php',
		type: 'GET',
		data: ({keywords: keywords}),
		success:function(results) {
			$('#staff-list').html(results);
			$('#staff-list').removeClass('loading');
		},
		error: function(results, textStatus, jqXHR) {
			//add error messages as needed console.log(jqXHR.responseText);
		}
	});
}
