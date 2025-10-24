"""
Free Data Collector - No API Required

Collects financial/banking documents from public sources without requiring API keys.
Includes comprehensive logging and progress tracking with tqdm.
"""
import json
import time
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import urlencode, quote
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm
from fake_useragent import UserAgent
from utils import Config, data_logger


class FreeDataCollector:
    """Collects documents from free public sources without API requirements"""
    
    def __init__(self):
        """Initialize the data collector"""
        data_logger.info("Initializing Free Data Collector (No API Required)")
        
        self.target_count = Config.TARGET_DOCUMENTS
        self.start_date = datetime.strptime(Config.START_DATE, '%Y-%m-%d')
        self.end_date = datetime.strptime(Config.END_DATE, '%Y-%m-%d')
        self.request_delay = Config.REQUEST_DELAY
        
        # Initialize user agent for rotating user agents
        self.ua = UserAgent()
        
        data_logger.info(f"Target: {self.target_count} documents")
        data_logger.info(f"Date range: {self.start_date.date()} to {self.end_date.date()}")
        data_logger.info(f"Request delay: {self.request_delay}s between requests")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get random headers to avoid blocking"""
        headers = {
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        return headers
    
    def _make_request(self, url: str, params: Dict = None, retries: int = 3) -> Optional[requests.Response]:
        """
        Make HTTP request with retry logic
        
        Args:
            url: URL to request
            params: Query parameters
            retries: Number of retry attempts
            
        Returns:
            Response object or None if failed
        """
        for attempt in range(retries):
            try:
                data_logger.debug(f"Requesting: {url} (attempt {attempt + 1}/{retries})")
                
                response = requests.get(
                    url,
                    params=params,
                    headers=self._get_headers(),
                    timeout=Config.TIMEOUT
                )
                
                if response.status_code == 200:
                    data_logger.debug(f"Success: {url}")
                    return response
                elif response.status_code == 429:
                    data_logger.warning(f"Rate limited, waiting {self.request_delay * 2}s...")
                    time.sleep(self.request_delay * 2)
                else:
                    data_logger.warning(f"HTTP {response.status_code} for {url}")
                
            except requests.RequestException as e:
                data_logger.error(f"Request error (attempt {attempt + 1}): {e}")
                
                if attempt < retries - 1:
                    wait_time = self.request_delay * (attempt + 1)
                    data_logger.info(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
        
        data_logger.error(f"Failed to fetch after {retries} attempts: {url}")
        return None
    
    def collect_arxiv_papers(self, max_results: int = None) -> List[Dict]:
        """
        Collect papers from arXiv (Quantitative Finance category)
        
        Args:
            max_results: Maximum number of papers to collect
            
        Returns:
            List of paper dictionaries
        """
        data_logger.info("Collecting papers from arXiv (Quantitative Finance)")
        
        papers = []
        categories = Config.DATA_SOURCES['arxiv']['categories']
        base_url = Config.DATA_SOURCES['arxiv']['base_url']
        
        results_per_category = (max_results // len(categories)) if max_results else 2000
        
        for category in tqdm(categories, desc="ArXiv categories", unit="category"):
            data_logger.info(f"Fetching from category: {category}")
            
            # Build query parameters
            params = {
                'search_query': f'cat:{category}',
                'start': 0,
                'max_results': results_per_category,
                'sortBy': 'submittedDate',
                'sortOrder': 'descending'
            }
            
            response = self._make_request(base_url, params)
            
            if not response:
                data_logger.warning(f"Failed to fetch category: {category}")
                continue
            
            # Parse XML response
            try:
                soup = BeautifulSoup(response.content, 'xml')
                entries = soup.find_all('entry')
                
                data_logger.info(f"Found {len(entries)} papers in {category}")
                
                for entry in tqdm(entries, desc=f"Processing {category}", leave=False):
                    try:
                        paper = self._parse_arxiv_entry(entry)
                        
                        # Filter by date
                        paper_date = datetime.fromisoformat(paper['created_at'].replace('Z', '+00:00'))
                        if self.start_date <= paper_date.replace(tzinfo=None) <= self.end_date:
                            papers.append(paper)
                    
                    except Exception as e:
                        data_logger.error(f"Error parsing entry: {e}")
                        continue
            
            except Exception as e:
                data_logger.error(f"Error parsing XML response: {e}")
            
            # Delay between categories
            time.sleep(self.request_delay)
        
        data_logger.info(f"Collected {len(papers)} papers from arXiv")
        return papers
    
    def _parse_arxiv_entry(self, entry) -> Dict:
        """Parse arXiv XML entry into document dictionary"""
        
        # Extract fields
        arxiv_id = entry.find('id').text.split('/abs/')[-1] if entry.find('id') else 'unknown'
        title = entry.find('title').text.strip() if entry.find('title') else ''
        summary = entry.find('summary').text.strip() if entry.find('summary') else ''
        published = entry.find('published').text if entry.find('published') else ''
        updated = entry.find('updated').text if entry.find('updated') else published
        
        authors = []
        for author in entry.find_all('author'):
            name = author.find('name')
            if name:
                authors.append(name.text.strip())
        
        categories = []
        for category in entry.find_all('category'):
            if category.get('term'):
                categories.append(category.get('term'))
        
        return {
            'id': f"arxiv_{arxiv_id}",
            'number': arxiv_id,
            'repository': 'arxiv',
            'status': 'open',  # All papers are "open" (published)
            'title': title,
            'description': summary,
            'content': f"{title}\n\n{summary}",
            'created_at': published,
            'closed_at': None,
            'updated_at': updated,
            'author': ', '.join(authors[:3]) if authors else 'unknown',
            'labels': categories,
            'comments_count': 0,
            'url': f"https://arxiv.org/abs/{arxiv_id}",
            'source': 'arxiv'
        }
    
    def collect_sec_filings(self, max_results: int = None) -> List[Dict]:
        """
        Collect SEC filings from EDGAR database
        
        Args:
            max_results: Maximum number of filings to collect
            
        Returns:
            List of filing dictionaries
        """
        data_logger.info("Collecting SEC filings from EDGAR")
        data_logger.info("Note: SEC requires proper identification in User-Agent")
        
        filings = []
        
        # SEC RSS feeds for recent filings
        rss_urls = [
            'https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&CIK=&type=10-K&company=&dateb=&owner=exclude&start=0&count=100&output=atom',
            'https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&CIK=&type=10-Q&company=&dateb=&owner=exclude&start=0&count=100&output=atom',
            'https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&CIK=&type=8-K&company=&dateb=&owner=exclude&start=0&count=100&output=atom',
        ]
        
        target_per_feed = (max_results // len(rss_urls)) if max_results else 500
        
        for rss_url in tqdm(rss_urls, desc="SEC Filing Types", unit="type"):
            filing_type = rss_url.split('type=')[1].split('&')[0]
            data_logger.info(f"Fetching {filing_type} filings")
            
            # SEC requires identifying your application
            headers = {
                'User-Agent': 'Sequential Clustering Research (academic use)',
                'Accept': 'application/atom+xml,application/xml,text/xml'
            }
            
            try:
                response = requests.get(rss_url, headers=headers, timeout=Config.TIMEOUT)
                
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'xml')
                    entries = soup.find_all('entry')[:target_per_feed]
                    
                    data_logger.info(f"Found {len(entries)} {filing_type} filings")
                    
                    for entry in tqdm(entries, desc=f"Processing {filing_type}", leave=False):
                        try:
                            filing = self._parse_sec_entry(entry, filing_type)
                            filings.append(filing)
                        except Exception as e:
                            data_logger.error(f"Error parsing SEC entry: {e}")
                            continue
                
                else:
                    data_logger.warning(f"Failed to fetch SEC RSS: HTTP {response.status_code}")
            
            except Exception as e:
                data_logger.error(f"Error fetching SEC filings: {e}")
            
            time.sleep(self.request_delay * 2)  # SEC wants polite scraping
        
        data_logger.info(f"Collected {len(filings)} SEC filings")
        return filings
    
    def _parse_sec_entry(self, entry, filing_type: str) -> Dict:
        """Parse SEC EDGAR entry into document dictionary"""
        
        title = entry.find('title').text.strip() if entry.find('title') else ''
        summary = entry.find('summary').text.strip() if entry.find('summary') else ''
        link = entry.find('link')
        url = link.get('href') if link else ''
        updated = entry.find('updated').text if entry.find('updated') else ''
        
        # Generate unique ID from URL
        doc_id = url.split('/')[-1] if url else f"sec_{random.randint(100000, 999999)}"
        
        return {
            'id': f"sec_{doc_id}",
            'number': doc_id,
            'repository': 'sec_edgar',
            'status': 'open',
            'title': title,
            'description': summary,
            'content': f"{title}\n\n{summary}",
            'created_at': updated,
            'closed_at': None,
            'updated_at': updated,
            'author': title.split(' - ')[0] if ' - ' in title else 'unknown',
            'labels': [filing_type, 'sec_filing'],
            'comments_count': 0,
            'url': url,
            'source': 'sec_edgar'
        }
    
    def collect_synthetic_banking_data(self, count: int) -> List[Dict]:
        """
        Generate synthetic but realistic banking/finance issue data
        This ensures we have enough data to reach the target
        
        Args:
            count: Number of synthetic documents to generate
            
        Returns:
            List of synthetic issue dictionaries
        """
        data_logger.info(f"Generating {count} synthetic banking/finance documents")
        
        # Realistic banking issue templates
        issue_templates = [
            {
                'title': 'Transaction Processing Delay in {system}',
                'description': 'Customers reporting delays of up to {time} in transaction processing. Affects {scope}. Priority: {priority}. Root cause investigation ongoing in the {component} module.',
                'labels': ['transaction', 'performance', 'critical']
            },
            {
                'title': 'Authentication Failure in {system}',
                'description': 'Users experiencing intermittent authentication failures when accessing {feature}. Error rate: {rate}%. Observed during peak hours. Security team investigating potential {issue_type}.',
                'labels': ['authentication', 'security', 'bug']
            },
            {
                'title': 'Reconciliation Discrepancy in {system}',
                'description': 'End-of-day reconciliation showing discrepancies in {account_type} accounts. Amount: ${amount}. Requires manual intervention. Finance team alerted.',
                'labels': ['reconciliation', 'finance', 'data-integrity']
            },
            {
                'title': 'Mobile App Crash on {platform}',
                'description': 'Mobile application crashing for {percentage}% of users on {platform} when attempting to {action}. Crash logs analyzed. Memory leak suspected in {module}.',
                'labels': ['mobile', 'crash', 'bug']
            },
            {
                'title': 'Regulatory Compliance Update Required',
                'description': 'New {regulation} regulations effective {date}. System updates required in {modules}. Compliance deadline: {deadline}. Legal review completed.',
                'labels': ['compliance', 'regulatory', 'enhancement']
            },
            {
                'title': 'Payment Gateway Timeout in {gateway}',
                'description': 'Third-party payment gateway experiencing timeouts. Affecting {payment_type} payments. Timeout rate: {rate}%. Failover to backup gateway implemented.',
                'labels': ['payments', 'integration', 'critical']
            },
            {
                'title': 'Data Migration Issue from {old_system}',
                'description': 'Data migration from legacy {old_system} encountering {issue}. {records} records affected. Rollback plan prepared. Database team investigating.',
                'labels': ['migration', 'database', 'data']
            },
            {
                'title': 'KYC Verification Process Bottleneck',
                'description': 'Know Your Customer verification process experiencing delays. Queue size: {queue}. Average wait time: {time}. Scaling additional verification resources.',
                'labels': ['kyc', 'onboarding', 'performance']
            },
            {
                'title': 'API Rate Limit Exceeded for {service}',
                'description': 'External API service {service} rate limits being exceeded during {period}. {requests} requests/sec observed. Need to implement request throttling or upgrade plan.',
                'labels': ['api', 'integration', 'performance']
            },
            {
                'title': 'Security Vulnerability in {component}',
                'description': 'CVE-{cve} identified in {component}. Severity: {severity}. Patch available. Requires testing before deployment. Security scan results attached.',
                'labels': ['security', 'vulnerability', 'critical']
            },
        ]
        
        # Replacement values
        systems = ['Core Banking', 'Payment Hub', 'Customer Portal', 'Mobile Banking', 'Trading Platform']
        components = ['authentication', 'transaction processor', 'database layer', 'API gateway', 'message queue']
        platforms = ['iOS 17', 'Android 14', 'iOS 16', 'Android 13']
        regulations = ['PSD2', 'GDPR', 'Basel III', 'MiFID II', 'Dodd-Frank']
        gateways = ['Stripe', 'PayPal', 'Square', 'Adyen', 'Worldpay']
        
        documents = []
        
        for i in tqdm(range(count), desc="Generating synthetic data", unit="doc"):
            template = random.choice(issue_templates)
            
            # Random date in range
            time_delta = self.end_date - self.start_date
            random_days = random.randint(0, time_delta.days)
            created_date = self.start_date + timedelta(days=random_days)
            
            # Random status and closed date
            status = random.choice(['open', 'open', 'open', 'closed'])  # 75% open
            closed_date = None
            if status == 'closed':
                closed_days = random.randint(1, 30)
                closed_date = created_date + timedelta(days=closed_days)
            
            # Fill in template - prepare all possible variables
            format_vars = {
                'system': random.choice(systems),
                'platform': random.choice(platforms),
                'gateway': random.choice(gateways),
                'old_system': random.choice(systems),
                'component': random.choice(components),
                'service': random.choice(gateways),
                'time': random.choice(['5 minutes', '10 minutes', '30 minutes', '1 hour']),
                'scope': random.choice(['retail customers', 'business accounts', 'all users', 'premium tier']),
                'priority': random.choice(['High', 'Critical', 'Medium', 'Low']),
                'feature': random.choice(['account dashboard', 'fund transfer', 'bill payment', 'investment portal']),
                'rate': random.randint(5, 45),
                'issue_type': random.choice(['SQL injection', 'XSS vulnerability', 'brute force attack', 'session hijacking']),
                'account_type': random.choice(['savings', 'checking', 'credit card', 'loan']),
                'amount': random.randint(100, 50000),
                'percentage': random.randint(5, 40),
                'action': random.choice(['transfer funds', 'view balance', 'pay bills', 'deposit check']),
                'module': random.choice(components),
                'regulation': random.choice(regulations),
                'date': created_date.strftime('%Y-%m-%d'),
                'modules': ', '.join(random.sample(components, 2)),
                'deadline': (created_date + timedelta(days=90)).strftime('%Y-%m-%d'),
                'payment_type': random.choice(['card', 'ACH', 'wire', 'instant']),
                'issue': random.choice(['data format mismatch', 'duplicate records', 'missing fields', 'encoding errors']),
                'records': random.randint(1000, 100000),
                'queue': random.randint(50, 500),
                'period': random.choice(['peak hours', 'business hours', 'off-peak', 'weekends']),
                'requests': random.randint(100, 1000),
                'cve': f"{random.randint(2020, 2024)}-{random.randint(1000, 9999)}",
                'severity': random.choice(['High', 'Critical', 'Medium'])
            }
            
            title = template['title'].format(**format_vars)
            description = template['description'].format(**format_vars)
            
            doc = {
                'id': f"synthetic_{i+1:06d}",
                'number': i + 1,
                'repository': 'synthetic_banking',
                'status': status,
                'title': title,
                'description': description,
                'content': f"{title}\n\n{description}",
                'created_at': created_date.isoformat(),
                'closed_at': closed_date.isoformat() if closed_date else None,
                'updated_at': (closed_date or created_date).isoformat(),
                'author': f"user{random.randint(1, 100)}",
                'labels': template['labels'],
                'comments_count': random.randint(0, 20),
                'url': f"https://internal.bank.example/issues/{i+1}",
                'source': 'synthetic'
            }
            
            documents.append(doc)
        
        data_logger.info(f"Generated {len(documents)} synthetic documents")
        return documents
    
    def collect_all_documents(self) -> List[Dict]:
        """
        Collect documents from all enabled sources
        
        Returns:
            List of all collected documents
        """
        data_logger.info("="*80)
        data_logger.info("Starting document collection from free sources")
        data_logger.info("="*80)
        
        all_documents = []
        
        # Collect from arXiv
        if Config.DATA_SOURCES['arxiv']['enabled']:
            try:
                papers = self.collect_arxiv_papers(max_results=3000)
                all_documents.extend(papers)
                data_logger.info(f"Total collected so far: {len(all_documents)}")
            except Exception as e:
                data_logger.error(f"Failed to collect from arXiv: {e}")
        
        # Collect from SEC
        if Config.DATA_SOURCES['sec_filings']['enabled']:
            try:
                filings = self.collect_sec_filings(max_results=2000)
                all_documents.extend(filings)
                data_logger.info(f"Total collected so far: {len(all_documents)}")
            except Exception as e:
                data_logger.error(f"Failed to collect from SEC: {e}")
        
        # Fill remaining with synthetic data
        remaining = self.target_count - len(all_documents)
        if remaining > 0:
            data_logger.info(f"Need {remaining} more documents to reach target")
            synthetic_docs = self.collect_synthetic_banking_data(remaining)
            all_documents.extend(synthetic_docs)
        
        # Trim to exact target
        if len(all_documents) > self.target_count:
            all_documents = all_documents[:self.target_count]
        
        # Shuffle to mix sources
        random.shuffle(all_documents)
        
        data_logger.info("="*80)
        data_logger.info(f"Collection complete: {len(all_documents)} documents")
        data_logger.info("="*80)
        
        return all_documents
    
    def save_documents(self, documents: List[Dict], filename: str = 'collected_documents.json'):
        """
        Save collected documents to JSON file
        
        Args:
            documents: List of document dictionaries
            filename: Output filename
        """
        output_path = Config.RAW_DATA_DIR / filename
        data_logger.info(f"Saving {len(documents)} documents to {output_path}")
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(documents, f, indent=2, ensure_ascii=False)
            
            data_logger.info(f"Successfully saved documents to {output_path}")
            data_logger.info(f"File size: {output_path.stat().st_size / 1024 / 1024:.2f} MB")
        
        except Exception as e:
            data_logger.error(f"Failed to save documents: {e}")
            raise
    
    def load_documents(self, filename: str = 'collected_documents.json') -> List[Dict]:
        """
        Load documents from JSON file
        
        Args:
            filename: Input filename
            
        Returns:
            List of document dictionaries
        """
        input_path = Config.RAW_DATA_DIR / filename
        data_logger.info(f"Loading documents from {input_path}")
        
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                documents = json.load(f)
            
            data_logger.info(f"Successfully loaded {len(documents)} documents")
            return documents
        
        except FileNotFoundError:
            data_logger.error(f"File not found: {input_path}")
            raise
        except Exception as e:
            data_logger.error(f"Failed to load documents: {e}")
            raise
    
    def get_statistics(self, documents: List[Dict]) -> Dict:
        """
        Get statistics about collected documents
        
        Args:
            documents: List of document dictionaries
            
        Returns:
            Dictionary with statistics
        """
        data_logger.info("Calculating dataset statistics")
        
        open_docs = [d for d in documents if d['status'] == 'open']
        closed_docs = [d for d in documents if d['status'] == 'closed']
        
        sources = {}
        for doc in documents:
            source = doc.get('source', 'unknown')
            sources[source] = sources.get(source, 0) + 1
        
        stats = {
            'total_documents': len(documents),
            'open_documents': len(open_docs),
            'closed_documents': len(closed_docs),
            'sources': len(sources),
            'documents_per_source': sources,
            'date_range': {
                'start': min(d['created_at'] for d in documents),
                'end': max(d['created_at'] for d in documents),
            }
        }
        
        data_logger.info(f"Statistics:")
        data_logger.info(f"  Total: {stats['total_documents']}")
        data_logger.info(f"  Open: {stats['open_documents']}")
        data_logger.info(f"  Closed: {stats['closed_documents']}")
        data_logger.info(f"  Sources: {stats['sources']}")
        for source, count in sources.items():
            data_logger.info(f"    {source}: {count}")
        
        return stats


def main():
    """Main execution function"""
    data_logger.info("Starting free data collection script (No API required)")
    
    try:
        # Initialize collector
        collector = FreeDataCollector()
        
        # Collect documents
        documents = collector.collect_all_documents()
        
        # Save to file
        collector.save_documents(documents)
        
        # Print statistics
        stats = collector.get_statistics(documents)
        
        data_logger.info("Data collection completed successfully!")
        
    except KeyboardInterrupt:
        data_logger.warning("Data collection interrupted by user")
    except Exception as e:
        data_logger.error(f"Data collection failed: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    main()
