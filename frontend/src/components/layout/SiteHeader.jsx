import { Link } from 'react-router-dom'
import OhioStateNav from './OhioStateNav'

function SiteHeader() {
  return (
    <header>
      <a className="autodoc-skip-link" href="#main-content">Skip to main content</a>
      <OhioStateNav />
      <div id="masthead" className="bux-header">
        <div className="bux-container bux-grid">
          <div className="bux-header__col bux-header__col--left bux-grid__cell bux-grid__cell--12 bux-grid__cell--8@md bux-grid__cell--9@xl">
            <div className="bux-header__site-name-container">
              <div className="bux-header__site-name">
                <Link className="bux-header__site-name__link" to="/">
                  <span className="bux-header__site-name__link__text">AutoDoc</span>
                </Link>
                <div className="bux-header__site-name-slogan">Nonprofit document assistant</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  )
}

export default SiteHeader
