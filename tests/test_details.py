from scrapers import infojobs, linkedin


def test_linkedin_extract_job_id_e_detalhes():
    assert linkedin._extract_job_id("https://br.linkedin.com/jobs/view/analista-soc-1234567890") == "1234567890"
    assert linkedin._extract_job_id("https://www.linkedin.com/jobs/view/9876543210/") == "9876543210"
    page = """
    <div class="show-more-less-html__markup"><p>Minimo de 5 anos de experiencia.</p></div>
    <ul class="description__job-criteria-list">
      <li class="description__job-criteria-item">
        <h3 class="description__job-criteria-subheader">Seniority level</h3>
        <span class="description__job-criteria-text">Mid-Senior level</span>
      </li>
    </ul>
    """
    desc, sen = linkedin._extract_details_from_html(page)
    assert desc == "Minimo de 5 anos de experiencia."
    assert sen == "Mid-Senior level"


def test_infojobs_extract_detalhes_jsonld_e_meta():
    page_jsonld = """
    <script type="application/ld+json">
    {"@type":"JobPosting","description":"<p>Exige 3 anos em SOC.</p>","experienceRequirements":"3 anos"}
    </script>
    """
    desc, sen = infojobs._extract_details_from_html(page_jsonld)
    assert desc == "Exige 3 anos em SOC."
    assert sen == "3 anos"

    page_meta = '<meta name="description" content="Resumo da vaga de ciberseguranca.">'
    desc2, sen2 = infojobs._extract_details_from_html(page_meta)
    assert desc2 == "Resumo da vaga de ciberseguranca."
    assert sen2 == ""
