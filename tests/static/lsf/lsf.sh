#!/bin/bash
#BSUB -J {{job_name}}
{%- if partition %}
#BSUB -q {{partition}}
{%- endif %}
#BSUB -o time.out
#BSUB -n {{cores}}
#BSUB -cwd {{working_directory}}
#BSUB -e error.out
{%- if run_time_max %}
#BSUB -W {{ [1, run_time_max // 60]|max }}
{%- endif %}
{%- if dependency_list %}
#BSUB -w "done({{ dependency_list | join(') && done(') }})"
{%- endif %}
{%- if memory_max %}
#BSUB -M {{memory_max}}
{%- endif %}

{{command}}